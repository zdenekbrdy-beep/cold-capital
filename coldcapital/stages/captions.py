from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import whisper


@dataclass
class Word:
    word: str
    start: float
    end: float


def transcribe_word_timestamps(audio_path: Path, model_name: str = "base") -> list[Word]:
    model = whisper.load_model(model_name)
    result = model.transcribe(str(audio_path), word_timestamps=True, verbose=False)
    out: list[Word] = []
    for seg in result["segments"]:
        for w in seg.get("words", []):
            text = w["word"].strip()
            if not text:
                continue
            out.append(Word(text, float(w["start"]), float(w["end"])))
    return out


def _format_ts(t: float) -> str:
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(words: list[Word], output_path: Path, *, max_words_per_line: int = 4) -> Path:
    lines: list[str] = []
    idx = 1
    chunk: list[Word] = []
    for w in words:
        chunk.append(w)
        if len(chunk) >= max_words_per_line:
            start = chunk[0].start
            end = chunk[-1].end
            text = " ".join(c.word for c in chunk)
            lines.append(f"{idx}\n{_format_ts(start)} --> {_format_ts(end)}\n{text}\n")
            idx += 1
            chunk = []
    if chunk:
        start = chunk[0].start
        end = chunk[-1].end
        text = " ".join(c.word for c in chunk)
        lines.append(f"{idx}\n{_format_ts(start)} --> {_format_ts(end)}\n{text}\n")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path
