from pathlib import Path
from unittest.mock import patch, MagicMock
from coldcapital.stages.captions import transcribe_word_timestamps, write_srt, Word


def test_transcribe_returns_word_timings(tmp_path: Path):
    fake_model = MagicMock()
    fake_model.transcribe.return_value = {
        "segments": [
            {"words": [
                {"word": " hello", "start": 0.0, "end": 0.5},
                {"word": " world", "start": 0.6, "end": 1.0},
            ]}
        ]
    }
    with patch("coldcapital.stages.captions.whisper.load_model", return_value=fake_model):
        words = transcribe_word_timestamps(tmp_path / "vo.mp3", model_name="base")
    assert [w.word for w in words] == ["hello", "world"]
    assert words[0].start == 0.0
    assert words[1].end == 1.0


def test_transcribe_skips_empty_words(tmp_path: Path):
    fake_model = MagicMock()
    fake_model.transcribe.return_value = {
        "segments": [
            {"words": [
                {"word": " ", "start": 0.0, "end": 0.1},
                {"word": "real", "start": 0.2, "end": 0.5},
            ]}
        ]
    }
    with patch("coldcapital.stages.captions.whisper.load_model", return_value=fake_model):
        words = transcribe_word_timestamps(tmp_path / "vo.mp3", model_name="base")
    assert len(words) == 1
    assert words[0].word == "real"


def test_write_srt_groups_into_lines(tmp_path: Path):
    words = [
        Word("hello", 0.0, 0.4),
        Word("world", 0.4, 0.8),
        Word("from", 0.8, 1.0),
        Word("cold", 1.0, 1.3),
        Word("capital", 1.3, 1.8),
    ]
    out = tmp_path / "c.srt"
    write_srt(words, out, max_words_per_line=2)
    content = out.read_text(encoding="utf-8")
    assert "1\n" in content
    assert "hello world" in content
    assert "00:00:00,000 --> 00:00:00,800" in content


def test_write_srt_handles_remainder(tmp_path: Path):
    words = [Word("one", 0.0, 0.3), Word("two", 0.3, 0.6), Word("three", 0.6, 0.9)]
    out = tmp_path / "c.srt"
    write_srt(words, out, max_words_per_line=2)
    content = out.read_text(encoding="utf-8")
    assert "three" in content


def test_write_srt_creates_parent_dir(tmp_path: Path):
    words = [Word("hi", 0.0, 0.5)]
    out = tmp_path / "nested" / "caps.srt"
    write_srt(words, out, max_words_per_line=4)
    assert out.exists()
