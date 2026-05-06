import pytest
from pydantic import ValidationError
from coldcapital.models import (
    HookProposal, ScriptOutput, Beat, VideoJob, JobStage
)


def test_hook_proposal_minimum():
    h = HookProposal(
        pillar="biases",
        pattern="number_counterintuitive",
        hook_text="97% of people think saving builds wealth. Buffett proved them wrong.",
        rationale="Names a contrarian truth and anchors with credible figure.",
    )
    assert h.pillar == "biases"


def test_script_output_validates_beats():
    s = ScriptOutput(
        hook="hook line",
        beats=[
            Beat(text="beat one", b_roll_keywords=["money", "city"]),
            Beat(text="beat two", b_roll_keywords=["brain"]),
        ],
        punchline="strong line",
        loop="loop line",
        b_roll_keywords=["wealth", "psychology"],
        caption_emphasis_words=["wealth", "broke"],
    )
    assert len(s.beats) == 2


def test_script_output_rejects_no_beats():
    with pytest.raises(ValidationError):
        ScriptOutput(
            hook="x",
            beats=[],
            punchline="y",
            loop="z",
            b_roll_keywords=[],
            caption_emphasis_words=[],
        )


def test_video_job_default_stage_is_ideation():
    job = VideoJob(slug="2026-05-05-test", title="Test")
    assert job.stage == JobStage.IDEATION


def test_full_voiceover_text_joins_all_parts():
    s = ScriptOutput(
        hook="Hook.",
        beats=[Beat(text="Beat one."), Beat(text="Beat two.")],
        punchline="Punchline.",
        loop="Loop.",
        b_roll_keywords=[],
        caption_emphasis_words=[],
    )
    text = s.full_voiceover_text()
    assert "Hook." in text
    assert "Beat one." in text
    assert "Punchline." in text
    assert "Loop." in text
