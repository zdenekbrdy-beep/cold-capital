from pathlib import Path
from coldcapital.state import StateStore
from coldcapital.models import VideoJob, JobStage


def test_create_and_load_job(tmp_path: Path):
    store = StateStore(tmp_path / "state.json")
    job = VideoJob(slug="2026-05-05-cog-bias", title="Cognitive bias #1")
    store.put(job)
    loaded = store.get("2026-05-05-cog-bias")
    assert loaded.title == "Cognitive bias #1"
    assert loaded.stage == JobStage.IDEATION


def test_update_stage(tmp_path: Path):
    store = StateStore(tmp_path / "state.json")
    job = VideoJob(slug="x", title="x")
    store.put(job)
    job.stage = JobStage.SCRIPT
    store.put(job)
    assert store.get("x").stage == JobStage.SCRIPT


def test_list_jobs(tmp_path: Path):
    store = StateStore(tmp_path / "state.json")
    store.put(VideoJob(slug="a", title="a"))
    store.put(VideoJob(slug="b", title="b"))
    jobs = store.list_jobs()
    assert {j.slug for j in jobs} == {"a", "b"}


def test_get_missing_raises_key_error(tmp_path: Path):
    store = StateStore(tmp_path / "state.json")
    try:
        store.get("nonexistent")
        assert False, "should have raised"
    except KeyError:
        pass
