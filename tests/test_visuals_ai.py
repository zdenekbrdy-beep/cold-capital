from pathlib import Path
import json
import respx
import httpx
import pytest
from coldcapital.stages.visuals_ai import ComfyUIClient, queue_wan_clip, _inject_prompt


def test_inject_prompt_replaces_placeholder(tmp_path: Path):
    workflow = {
        "3": {"inputs": {"text": "PROMPT_PLACEHOLDER", "seed": 0}, "class_type": "CLIPTextEncode"}
    }
    result = _inject_prompt(workflow, "gold coins falling")
    assert result["3"]["inputs"]["text"] == "gold coins falling"


def test_inject_prompt_leaves_non_placeholder_alone():
    workflow = {
        "3": {"inputs": {"text": "existing text", "seed": 0}, "class_type": "CLIPTextEncode"}
    }
    result = _inject_prompt(workflow, "gold coins falling")
    assert result["3"]["inputs"]["text"] == "existing text"


@respx.mock
def test_queue_wan_clip_submits_and_downloads(tmp_path: Path, monkeypatch):
    monkeypatch.setattr("coldcapital.stages.visuals_ai._WORKFLOW_CACHE", None)

    workflow_path = tmp_path / "wf.json"
    workflow_path.write_text(json.dumps(
        {"3": {"inputs": {"text": "PROMPT_PLACEHOLDER", "seed": 0}}}
    ))

    respx.post("http://127.0.0.1:8188/prompt").mock(
        return_value=httpx.Response(200, json={"prompt_id": "abc"})
    )
    respx.get("http://127.0.0.1:8188/history/abc").mock(
        return_value=httpx.Response(200, json={
            "abc": {
                "outputs": {
                    "9": {"gifs": [{"filename": "out.mp4", "subfolder": "", "type": "output"}]}
                }
            }
        })
    )
    respx.get("http://127.0.0.1:8188/view").mock(
        return_value=httpx.Response(200, content=b"FAKEAIVIDEO")
    )

    client = ComfyUIClient(base_url="http://127.0.0.1:8188")
    out = tmp_path / "ai_clip.mp4"
    result = queue_wan_clip(
        client=client,
        workflow_path=workflow_path,
        prompt="gold coins falling slow motion",
        output_path=out,
        poll_interval_s=0,
    )
    assert result == out
    assert out.read_bytes() == b"FAKEAIVIDEO"


@respx.mock
def test_queue_wan_clip_times_out(tmp_path: Path, monkeypatch):
    monkeypatch.setattr("coldcapital.stages.visuals_ai._WORKFLOW_CACHE", None)

    workflow_path = tmp_path / "wf.json"
    workflow_path.write_text(json.dumps({"3": {"inputs": {"text": "PROMPT_PLACEHOLDER"}}}))

    respx.post("http://127.0.0.1:8188/prompt").mock(
        return_value=httpx.Response(200, json={"prompt_id": "xyz"})
    )
    respx.get("http://127.0.0.1:8188/history/xyz").mock(
        return_value=httpx.Response(200, json={"xyz": {"outputs": {}}})
    )

    client = ComfyUIClient(base_url="http://127.0.0.1:8188")
    with pytest.raises(TimeoutError):
        queue_wan_clip(
            client=client,
            workflow_path=workflow_path,
            prompt="test",
            output_path=tmp_path / "out.mp4",
            poll_interval_s=0,
            max_wait_s=0.001,
        )
