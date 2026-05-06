from pathlib import Path
from unittest.mock import MagicMock
import pytest
from coldcapital.stages.voiceover import synthesize_voiceover


def test_synthesize_writes_mp3(tmp_path: Path):
    fake_client = MagicMock()
    fake_response = MagicMock()
    fake_response.content = b"\xff\xfbFAKEMP3"
    fake_client.audio.speech.create.return_value = fake_response

    out_path = tmp_path / "vo.mp3"
    result = synthesize_voiceover(
        client=fake_client,
        model="tts-1-hd",
        voice="onyx",
        text="hello world",
        output_path=out_path,
    )
    assert result == out_path
    assert out_path.read_bytes() == b"\xff\xfbFAKEMP3"
    fake_client.audio.speech.create.assert_called_once()


def test_synthesize_raises_on_empty_text(tmp_path: Path):
    fake_client = MagicMock()
    with pytest.raises(ValueError, match="empty"):
        synthesize_voiceover(
            client=fake_client,
            model="tts-1-hd",
            voice="onyx",
            text="   ",
            output_path=tmp_path / "vo.mp3",
        )


def test_synthesize_creates_parent_directory(tmp_path: Path):
    fake_client = MagicMock()
    fake_response = MagicMock()
    fake_response.content = b"FAKEMP3"
    fake_client.audio.speech.create.return_value = fake_response

    out_path = tmp_path / "nested" / "dir" / "vo.mp3"
    synthesize_voiceover(
        client=fake_client,
        model="tts-1-hd",
        voice="onyx",
        text="hello",
        output_path=out_path,
    )
    assert out_path.exists()
