from __future__ import annotations
from pathlib import Path
import httpx

PEXELS_SEARCH = "https://api.pexels.com/videos/search"


def search_pexels_videos(*, query: str, api_key: str, per_page: int = 5) -> list[str]:
    headers = {"Authorization": api_key}
    params = {"query": query, "per_page": per_page, "orientation": "portrait", "size": "medium"}
    r = httpx.get(PEXELS_SEARCH, headers=headers, params=params, timeout=30.0)
    r.raise_for_status()
    out: list[str] = []
    for v in r.json().get("videos", []):
        portrait_files = [f for f in v.get("video_files", []) if f.get("height", 0) >= f.get("width", 0)]
        if not portrait_files:
            continue
        portrait_files.sort(key=lambda f: f.get("width", 0), reverse=True)
        out.append(portrait_files[0]["link"])
    return out


def download_clip(url: str, output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with httpx.stream("GET", url, timeout=120.0) as r:
        r.raise_for_status()
        with output_path.open("wb") as fh:
            for chunk in r.iter_bytes(chunk_size=64 * 1024):
                fh.write(chunk)
    return output_path


def fetch_clips_for_keywords(
    *,
    keywords: list[str],
    api_key: str,
    work_dir: Path,
    target_count: int,
) -> list[Path]:
    work_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for i, kw in enumerate(keywords):
        if len(paths) >= target_count:
            break
        urls = search_pexels_videos(query=kw, api_key=api_key, per_page=3)
        for j, url in enumerate(urls):
            if len(paths) >= target_count:
                break
            out = work_dir / f"stock_{i:02d}_{j:02d}.mp4"
            try:
                download_clip(url, out)
                paths.append(out)
            except httpx.HTTPError:
                continue
    return paths
