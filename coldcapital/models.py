from __future__ import annotations
from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, Field, field_validator


class JobStage(str, Enum):
    IDEATION = "ideation"
    SCRIPT = "script"
    VOICEOVER = "voiceover"
    VISUALS = "visuals"
    CAPTIONS = "captions"
    ASSEMBLE = "assemble"
    UPLOADED = "uploaded"
    FAILED = "failed"


class HookProposal(BaseModel):
    pillar: str
    pattern: str
    hook_text: str
    rationale: str


class Beat(BaseModel):
    text: str
    b_roll_keywords: list[str] = Field(default_factory=list)


class ScriptOutput(BaseModel):
    hook: str
    beats: list[Beat]
    punchline: str
    loop: str
    b_roll_keywords: list[str]
    caption_emphasis_words: list[str]

    @field_validator("beats")
    @classmethod
    def at_least_one_beat(cls, v: list[Beat]) -> list[Beat]:
        if not v:
            raise ValueError("at least one beat required")
        return v

    def full_voiceover_text(self) -> str:
        parts = [self.hook] + [b.text for b in self.beats] + [self.punchline, self.loop]
        return " ".join(parts)


class VideoJob(BaseModel):
    slug: str
    title: str
    pillar: str | None = None
    stage: JobStage = JobStage.IDEATION
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    script: ScriptOutput | None = None
    voiceover_path: str | None = None
    captions_path: str | None = None
    final_video_path: str | None = None
    youtube_video_id: str | None = None
    error: str | None = None
