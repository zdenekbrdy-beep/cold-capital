from __future__ import annotations
import argparse
import os
import re
from datetime import date
from pathlib import Path

from anthropic import Anthropic
from openai import OpenAI

from coldcapital.config import load_config, get_secret
from coldcapital.logging_setup import setup_logging, get_logger
from coldcapital.models import VideoJob, JobStage, HookProposal
from coldcapital.state import StateStore
from coldcapital.stages.ideation import generate_hooks
from coldcapital.stages.script import generate_script
from coldcapital.stages.voiceover import synthesize_voiceover
from coldcapital.stages.visuals_stock import fetch_clips_for_keywords
from coldcapital.stages.visuals_ai import ComfyUIClient, queue_wan_clip
from coldcapital.stages.captions import transcribe_word_timestamps, write_srt
from coldcapital.stages.assemble import assemble_video
from coldcapital.stages.upload import get_authenticated_youtube, upload_video

REPO = Path(__file__).resolve().parents[1]
log = get_logger("orchestrator")

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(date_str: str, title: str, max_len: int = 60) -> str:
    base = _SLUG_RE.sub("-", title.lower()).strip("-")
    full = f"{date_str}-{base}"
    return full[:max_len].rstrip("-")


def build_video_title(hook: str) -> str:
    suffix = " #Shorts"
    budget = 100 - len(suffix)
    head = hook.strip().rstrip(".!?")
    if len(head) > budget:
        head = head[: budget - 1].rstrip() + "…"
    return head + suffix


def build_description(script_text: str, pillar: str) -> str:
    return (
        f"{script_text}\n\n"
        f"Cold Capital decodes the psychology of wealth.\n"
        f"Subscribe for one short insight per day.\n\n"
        f"#Shorts #MoneyPsychology #BehavioralEconomics #{pillar.capitalize()}"
    )


def cmd_new(cfg: dict, store: StateStore, anth: Anthropic, oai: OpenAI) -> None:
    today = date.today().isoformat()
    proposals = generate_hooks(client=anth, model=cfg["llm"]["ideation_model"])
    log.info("hooks_generated", count=len(proposals))
    for i, p in enumerate(proposals, 1):
        print(f"\n[{i}] ({p.pillar} / {p.pattern})\n  {p.hook_text}\n  rationale: {p.rationale}")
    choice_raw = input("\nPick 1, 2, or 3 (or 'q' to abort): ").strip().lower()
    if choice_raw == "q":
        return
    choice = int(choice_raw) - 1
    hook = proposals[choice]

    slug = slugify(today, hook.hook_text)
    work = REPO / "data" / "videos" / slug
    work.mkdir(parents=True, exist_ok=True)

    job = VideoJob(slug=slug, title=hook.hook_text, pillar=hook.pillar)
    store.put(job)

    job.stage = JobStage.SCRIPT
    job.script = generate_script(client=anth, model=cfg["llm"]["script_model"], hook=hook)
    store.put(job)
    log.info("script_done", slug=slug)

    job.stage = JobStage.VOICEOVER
    vo_path = work / "voiceover.mp3"
    synthesize_voiceover(
        client=oai, model=cfg["voice"]["model"], voice=cfg["voice"]["voice_id"],
        text=job.script.full_voiceover_text(), output_path=vo_path,
        speed=cfg["voice"]["speed"],
    )
    job.voiceover_path = str(vo_path)
    store.put(job)
    log.info("voiceover_done", slug=slug)

    job.stage = JobStage.VISUALS
    store.put(job)
    stock_dir = work / "stock"
    all_keywords = job.script.b_roll_keywords + [
        kw for b in job.script.beats for kw in b.b_roll_keywords
    ]
    stock_clips = fetch_clips_for_keywords(
        keywords=all_keywords,
        api_key=get_secret("PEXELS_API_KEY"),
        work_dir=stock_dir,
        target_count=8,
    )
    log.info("stock_done", count=len(stock_clips))

    ai_clips: list[Path] = []
    if os.getenv("ENABLE_AI_BROLL", "0") == "1":
        ai_dir = work / "ai"
        comfy = ComfyUIClient(base_url=get_secret("COMFYUI_URL"))
        wf_path = REPO / "coldcapital" / "comfyui_workflows" / "wan_t2v.json"
        for i, kw in enumerate(job.script.b_roll_keywords[:2]):
            try:
                p = queue_wan_clip(
                    client=comfy,
                    workflow_path=wf_path,
                    prompt=f"{kw}, cinematic, dark moody lighting, vertical 9:16",
                    output_path=ai_dir / f"ai_{i:02d}.mp4",
                )
                ai_clips.append(p)
            except Exception as e:
                log.warning("ai_clip_failed", kw=kw, error=str(e))

    job.stage = JobStage.CAPTIONS
    words = transcribe_word_timestamps(vo_path, model_name="base")
    srt_path = work / "captions.srt"
    write_srt(words, srt_path, max_words_per_line=cfg["style"]["caption"]["max_words_per_line"])
    job.captions_path = str(srt_path)
    store.put(job)
    log.info("captions_done", slug=slug)

    job.stage = JobStage.ASSEMBLE
    final_path = work / "final.mp4"
    assemble_video(
        voiceover_path=vo_path,
        srt_path=srt_path,
        clip_paths=ai_clips + stock_clips,
        output_path=final_path,
        resolution=tuple(cfg["video"]["resolution"]),
        fps=cfg["video"]["fps"],
    )
    job.final_video_path = str(final_path)
    store.put(job)
    log.info("assembled", path=str(final_path))

    print(f"\nVideo ready: {final_path}")
    print("Review it, then run: uv run python -m coldcapital.orchestrator upload <slug> --privacy private")


def cmd_upload(cfg: dict, store: StateStore, slug: str, privacy: str) -> None:
    job = store.get(slug)
    if not job.final_video_path:
        raise RuntimeError("video not yet assembled - run 'new' first")
    youtube = get_authenticated_youtube(
        client_secret_path=Path(get_secret("YOUTUBE_CLIENT_SECRET_PATH")),
        token_path=Path(get_secret("YOUTUBE_TOKEN_PATH")),
    )
    title = build_video_title(job.script.hook if job.script else job.title)
    description = build_description(
        job.script.full_voiceover_text() if job.script else job.title,
        job.pillar or "money",
    )
    video_id = upload_video(
        youtube=youtube,
        file_path=Path(job.final_video_path),
        title=title,
        description=description,
        tags=["money", "psychology", "wealth", "shorts", job.pillar or "money"],
        privacy_status=privacy,
        category_id=cfg["upload"]["default_category_id"],
    )
    job.youtube_video_id = video_id
    job.stage = JobStage.UPLOADED
    store.put(job)
    print(f"Uploaded: https://youtu.be/{video_id}")


def cmd_list(store: StateStore) -> None:
    jobs = store.list_jobs()
    if not jobs:
        print("No jobs yet.")
        return
    for j in sorted(jobs, key=lambda x: x.created_at):
        yt = f"https://youtu.be/{j.youtube_video_id}" if j.youtube_video_id else "-"
        print(f"{j.slug:55s}  {j.stage.value:10s}  {yt}")


def main(argv: list[str] | None = None) -> int:
    setup_logging("INFO")
    parser = argparse.ArgumentParser(
        prog="python -m coldcapital.orchestrator",
        description="Cold Capital video pipeline",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("new", help="Generate and produce a new Short")
    p_up = sub.add_parser("upload", help="Upload a finished Short to YouTube")
    p_up.add_argument("slug", help="Video slug from 'list'")
    p_up.add_argument("--privacy", default=None, help="private|unlisted|public (default from config)")
    sub.add_parser("list", help="Show all jobs and their status")
    args = parser.parse_args(argv)

    cfg = load_config(REPO / "config.yaml")
    store = StateStore(REPO / "data" / "state.json")

    if args.cmd == "new":
        anth = Anthropic(api_key=get_secret("ANTHROPIC_API_KEY"))
        oai = OpenAI(api_key=get_secret("OPENAI_API_KEY"))
        cmd_new(cfg, store, anth, oai)
    elif args.cmd == "upload":
        privacy = args.privacy or cfg["upload"]["default_privacy"]
        cmd_upload(cfg, store, args.slug, privacy)
    elif args.cmd == "list":
        cmd_list(store)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
