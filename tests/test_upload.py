from pathlib import Path
from unittest.mock import MagicMock
from coldcapital.stages.upload import build_upload_body, upload_video


def test_build_upload_body_includes_required_fields():
    body = build_upload_body(
        title="Hook headline",
        description="Full description.\n\n#Shorts",
        tags=["money", "psychology", "shorts"],
        privacy_status="private",
        category_id="27",
    )
    assert body["snippet"]["title"] == "Hook headline"
    assert body["snippet"]["categoryId"] == "27"
    assert body["status"]["privacyStatus"] == "private"
    assert body["status"]["selfDeclaredMadeForKids"] is False
    assert "money" in body["snippet"]["tags"]


def test_build_upload_body_truncates_title_at_100():
    long_title = "A" * 200
    body = build_upload_body(
        title=long_title, description="d", tags=[],
        privacy_status="private", category_id="27",
    )
    assert len(body["snippet"]["title"]) == 100


def test_build_upload_body_truncates_tags_at_30():
    tags = [str(i) for i in range(50)]
    body = build_upload_body(
        title="t", description="d", tags=tags,
        privacy_status="private", category_id="27",
    )
    assert len(body["snippet"]["tags"]) == 30


def test_upload_video_calls_insert_and_returns_id(tmp_path: Path):
    video_file = tmp_path / "v.mp4"
    video_file.write_bytes(b"\x00")

    fake_youtube = MagicMock()
    fake_request = MagicMock()
    fake_request.next_chunk.side_effect = [
        (MagicMock(progress=0.5), None),
        (None, {"id": "abc123"}),
    ]
    fake_youtube.videos.return_value.insert.return_value = fake_request

    vid_id = upload_video(
        youtube=fake_youtube,
        file_path=video_file,
        title="t", description="d", tags=["a"],
        privacy_status="private", category_id="27",
    )
    assert vid_id == "abc123"
    fake_youtube.videos.return_value.insert.assert_called_once()
