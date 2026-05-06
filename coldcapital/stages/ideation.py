from __future__ import annotations
import json
from pathlib import Path
from anthropic import Anthropic
from coldcapital.models import HookProposal

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "ideation.md"

FORBIDDEN = [
    "insane", "crazy", "mind-blowing", "you won't believe", "you wont believe",
    "here's the truth", "secret nobody tells",
    "don't forget to like and subscribe", "dont forget to like",
]


def _load_prompt() -> str:
    return PROMPT_PATH.read_text(encoding="utf-8")


def _check_forbidden(hook_text: str) -> None:
    low = hook_text.lower()
    for phrase in FORBIDDEN:
        if phrase in low:
            raise ValueError(f"forbidden phrase in hook: {phrase!r}")


def _strip_markdown_codeblock(text: str) -> str:
    """Strip ```json ... ``` or ``` ... ``` wrappers from a response."""
    text = text.strip()
    if text.startswith("```"):
        # Remove opening fence (with optional language tag)
        first_newline = text.find("\n")
        if first_newline != -1:
            text = text[first_newline + 1:]
        # Remove closing fence
        if text.rstrip().endswith("```"):
            text = text.rstrip()[:-3].rstrip()
    return text.strip()


def generate_hooks(
    *,
    client: Anthropic,
    model: str,
    extra_context: str | None = None,
) -> list[HookProposal]:
    user_msg = "Generate 3 hook proposals now."
    if extra_context:
        user_msg += f"\n\nExtra context:\n{extra_context}"

    response = client.messages.create(
        model=model,
        max_tokens=1024,
        system=_load_prompt(),
        messages=[{"role": "user", "content": user_msg}],
    )
    text = _strip_markdown_codeblock(response.content[0].text)
    payload = json.loads(text)
    proposals = [HookProposal.model_validate(p) for p in payload["proposals"]]
    if len(proposals) != 3:
        raise ValueError(f"expected 3 proposals, got {len(proposals)}")
    for p in proposals:
        _check_forbidden(p.hook_text)
    return proposals
