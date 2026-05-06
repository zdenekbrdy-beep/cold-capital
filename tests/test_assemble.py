from pathlib import Path
from unittest.mock import patch, MagicMock
from coldcapital.stages.assemble import build_concat_filelist, assemble_video


def test_build_concat_filelist_writes_correct_format(tmp_path: Path):
    clips = [tmp_path / "a.mp4", tmp_path / "b.mp4"]
    for c in clips:
        c.write_bytes(b"")
    out = tmp_path / "list.txt"
    build_concat_filelist(clips, out)
    content = out.read_text(encoding="utf-8")
    assert content.count("file ") == 2
    assert "a.mp4" in content
    assert "b.mp4" in content


def test_build_concat_filelist_uses_absolute_posix_paths(tmp_path: Path):
    clip = tmp_path / "clip.mp4"
    clip.write_bytes(b"")
    out = tmp_path / "list.txt"
    build_concat_filelist([clip], out)
    content = out.read_text(encoding="utf-8")
    assert "/" in content
    assert "\\" not in content.replace("file '", "")


def test_assemble_video_invokes_ffmpeg(tmp_path: Path):
    voice = tmp_path / "vo.mp3"
    voice.write_bytes(b"MP3")
    srt = tmp_path / "c.srt"
    srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nhi there\n")
    clips = [tmp_path / "a.mp4"]
    clips[0].write_bytes(b"MP4")
    out = tmp_path / "final.mp4"

    with patch("coldcapital.stages.assemble.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0)
        assemble_video(
            voiceover_path=voice,
            srt_path=srt,
            clip_paths=clips,
            output_path=out,
            resolution=(1080, 1920),
            fps=30,
        )
    assert mock_run.called
    all_calls = mock_run.call_args_list
    assert len(all_calls) >= 1
    final_call_args = all_calls[-1][0][0]
    assert final_call_args[0] == "ffmpeg"
    assert str(voice) in final_call_args


def test_assemble_video_raises_on_ffmpeg_error(tmp_path: Path):
    voice = tmp_path / "vo.mp3"
    voice.write_bytes(b"MP3")
    srt = tmp_path / "c.srt"
    srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nhi\n")
    clips = [tmp_path / "a.mp4"]
    clips[0].write_bytes(b"MP4")
    out = tmp_path / "final.mp4"

    with patch("coldcapital.stages.assemble.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=1)
        try:
            assemble_video(
                voiceover_path=voice,
                srt_path=srt,
                clip_paths=clips,
                output_path=out,
                resolution=(1080, 1920),
                fps=30,
            )
            assert False, "should have raised RuntimeError"
        except RuntimeError as e:
            assert "ffmpeg" in str(e).lower()
