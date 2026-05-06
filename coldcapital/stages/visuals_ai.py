from __future__ import annotations
import json
import time
from pathlib import Path
import httpx

_WORKFLOW_CACHE: dict | None = None


class ComfyUIClient:
    def __init__(self, base_url: str, timeout: float = 600.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def submit(self, workflow: dict) -> str:
        r = httpx.post(f"{self.base_url}/prompt", json={"prompt": workflow}, timeout=self.timeout)
        r.raise_for_status()
        return r.json()["prompt_id"]

    def history(self, prompt_id: str) -> dict | None:
        r = httpx.get(f"{self.base_url}/history/{prompt_id}", timeout=30.0)
        r.raise_for_status()
        data = r.json()
        return data.get(prompt_id)

    def view(self, filename: str, subfolder: str, type_: str) -> bytes:
        r = httpx.get(
            f"{self.base_url}/view",
            params={"filename": filename, "subfolder": subfolder, "type": type_},
            timeout=120.0,
        )
        r.raise_for_status()
        return r.content


def _load_workflow(path: Path) -> dict:
    global _WORKFLOW_CACHE
    if _WORKFLOW_CACHE is None:
        _WORKFLOW_CACHE = json.loads(path.read_text(encoding="utf-8"))
    return json.loads(json.dumps(_WORKFLOW_CACHE))


def _inject_prompt(workflow: dict, prompt: str) -> dict:
    for node in workflow.values():
        if not isinstance(node, dict):
            continue
        inputs = node.get("inputs", {})
        if isinstance(inputs.get("text"), str) and inputs["text"] == "PROMPT_PLACEHOLDER":
            inputs["text"] = prompt
    return workflow


def queue_wan_clip(
    *,
    client: ComfyUIClient,
    workflow_path: Path,
    prompt: str,
    output_path: Path,
    poll_interval_s: float = 5.0,
    max_wait_s: float = 600.0,
) -> Path:
    wf = _inject_prompt(_load_workflow(workflow_path), prompt)
    prompt_id = client.submit(wf)

    started = time.monotonic()
    while time.monotonic() - started < max_wait_s:
        hist = client.history(prompt_id)
        if hist and hist.get("outputs"):
            for node_out in hist["outputs"].values():
                clips = node_out.get("gifs") or node_out.get("videos") or []
                if clips:
                    c = clips[0]
                    data = client.view(c["filename"], c.get("subfolder", ""), c.get("type", "output"))
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    output_path.write_bytes(data)
                    return output_path
        if poll_interval_s:
            time.sleep(poll_interval_s)
    raise TimeoutError(f"ComfyUI did not finish prompt {prompt_id} within {max_wait_s}s")
