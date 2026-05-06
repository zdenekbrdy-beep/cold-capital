from __future__ import annotations
from pathlib import Path
from openai import OpenAI


def synthesize_voiceover(
    *,
    client: OpenAI,
    model: str,
    voice: str,
    text: str,
    output_path: Path,
    speed: float = 1.0,
) -> Path:
    if not text.strip():
        raise ValueError("empty text")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    response = client.audio.speech.create(
        model=model,
        voice=voice,
        input=text,
        speed=speed,
        response_format="mp3",
    )
    output_path.write_bytes(response.content)
    return output_path
