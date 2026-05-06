from __future__ import annotations
import subprocess
import shlex
from pathlib import Path


def build_concat_filelist(clips: list[Path], out: Path) -> Path:
    lines = [f"file '{c.resolve().as_posix()}'" for c in clips]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def _normalize_clip(src: Path, dst: Path, resolution: tuple[int, int], fps: int) -> None:
    w, h = resolution
    vf = (
        f"scale={w}:{h}:force_original_aspect_ratio=increase,"
        f"crop={w}:{h},setsar=1,fps={fps}"
    )
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(src),
        "-vf", vf,
        "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        str(dst),
    ]
    subprocess.run(cmd, check=True)


def assemble_video(
    *,
    voiceover_path: Path,
    srt_path: Path,
    clip_paths: list[Path],
    output_path: Path,
    resolution: tuple[int, int],
    fps: int,
) -> Path:
    work = output_path.parent / "_work"
    work.mkdir(parents=True, exist_ok=True)

    normalized: list[Path] = []
    for i, c in enumerate(clip_paths):
        n = work / f"norm_{i:02d}.mp4"
        if not n.exists() or n.stat().st_size == 0:
            try:
                _normalize_clip(c, n, resolution, fps)
            except subprocess.CalledProcessError:
                continue
        normalized.append(n)

    if not normalized:
        normalized = clip_paths[:]

    concat_list = build_concat_filelist(normalized, work / "concat.txt")

    srt_filter = str(srt_path.resolve()).replace("\\", "/").replace(":", "\\:")
    vf = (
        f"subtitles='{srt_filter}':force_style="
        f"'FontName=Inter Black,Fontsize=22,PrimaryColour=&H00FFFFFF,"
        f"OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=300'"
    )

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_list),
        "-i", str(voiceover_path),
        "-vf", vf,
        "-map", "0:v:0", "-map", "1:a:0",
        "-shortest",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        str(output_path),
    ]
    result = subprocess.run(cmd)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {shlex.join(cmd)}")
    return output_path
