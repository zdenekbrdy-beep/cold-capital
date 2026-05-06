from pathlib import Path
from coldcapital.orchestrator import slugify, build_video_title, build_description


def test_slugify_creates_dated_slug():
    s = slugify("2026-05-05", "Why your brain keeps you broke!")
    assert s.startswith("2026-05-05-")
    assert "/" not in s
    assert " " not in s
    assert len(s) <= 60


def test_slugify_truncates_at_max_len():
    long_title = "a" * 200
    s = slugify("2026-05-05", long_title, max_len=30)
    assert len(s) <= 30


def test_build_video_title_appends_shorts():
    t = build_video_title("Why your brain keeps you broke")
    assert t.endswith("#Shorts")
    assert len(t) <= 100


def test_build_video_title_truncates_long_hook():
    hook = "A very long hook " * 20
    t = build_video_title(hook)
    assert len(t) <= 100
    assert t.endswith("#Shorts")


def test_build_description_contains_pillar():
    d = build_description("Full script text here.", "biases")
    assert "Cold Capital" in d
    assert "#Shorts" in d
    assert "Biases" in d
