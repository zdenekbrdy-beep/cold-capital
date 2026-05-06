from pathlib import Path
import respx
import httpx
from coldcapital.stages.visuals_stock import (
    search_pexels_videos, download_clip, fetch_clips_for_keywords
)


@respx.mock
def test_search_pexels_videos_returns_portrait_urls():
    respx.get("https://api.pexels.com/videos/search").mock(
        return_value=httpx.Response(200, json={
            "videos": [
                {"id": 1, "duration": 8, "video_files": [
                    {"width": 1080, "height": 1920, "link": "https://x.com/a.mp4"},
                    {"width": 720, "height": 1280, "link": "https://x.com/b.mp4"},
                ]},
                {"id": 2, "duration": 5, "video_files": [
                    {"width": 1080, "height": 1920, "link": "https://x.com/c.mp4"},
                ]},
            ]
        })
    )
    urls = search_pexels_videos(query="gold coins", api_key="k", per_page=2)
    assert "https://x.com/a.mp4" in urls
    assert "https://x.com/c.mp4" in urls


@respx.mock
def test_search_pexels_skips_landscape_only_videos():
    respx.get("https://api.pexels.com/videos/search").mock(
        return_value=httpx.Response(200, json={
            "videos": [
                {"id": 1, "duration": 8, "video_files": [
                    {"width": 1920, "height": 1080, "link": "https://x.com/landscape.mp4"},
                ]},
            ]
        })
    )
    urls = search_pexels_videos(query="test", api_key="k")
    assert urls == []


@respx.mock
def test_download_clip_writes_file(tmp_path: Path):
    respx.get("https://x.com/a.mp4").mock(
        return_value=httpx.Response(200, content=b"\x00\x00FAKEMP4")
    )
    out = tmp_path / "clip.mp4"
    download_clip("https://x.com/a.mp4", out)
    assert out.read_bytes() == b"\x00\x00FAKEMP4"


@respx.mock
def test_fetch_clips_respects_target_count(tmp_path: Path):
    respx.get("https://api.pexels.com/videos/search").mock(
        return_value=httpx.Response(200, json={
            "videos": [
                {"id": i, "video_files": [
                    {"width": 1080, "height": 1920, "link": f"https://x.com/{i}.mp4"}
                ]} for i in range(5)
            ]
        })
    )
    respx.get(url__regex=r"https://x\.com/\d+\.mp4").mock(
        return_value=httpx.Response(200, content=b"MP4")
    )
    paths = fetch_clips_for_keywords(
        keywords=["money", "brain"],
        api_key="k",
        work_dir=tmp_path / "clips",
        target_count=2,
    )
    assert len(paths) == 2
