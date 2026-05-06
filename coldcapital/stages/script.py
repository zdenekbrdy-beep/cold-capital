from __future__ import annotations
import json
from pathlib import Path
from anthropic import Anthropic
from coldcapital.models import HookProposal, ScriptOutput
from coldcapital.stages.ideation import _check_forbidden

PROMPTS_DIR = Path(__file__).resolve().parents[1] / "prompts"
SYSTEM_PATH = PROMPTS_DIR / "script_system.md"
EXAMPLES_PATH = PROMPTS_DIR / "script_examples.md"


def _load_system() -> str:
    base = SYSTEM_PATH.read_text(encoding="utf-8")
    examples = EXAMPLES_PATH.read_text(encoding="utf-8")
    return f"{base}\n\nReference examples (style, not content):\n{examples}"


def _strip_codeblock(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        start = 1
        end = len(lines)
        if lines[-1].strip() == "```":
            end = len(lines) - 1
        text = "\n".join(lines[start:end]).strip()
    return text


def _validate_no_forbidden(script: ScriptOutput) -> None:
    full = script.full_voiceover_text()
    _check_forbidden(full)


def generate_script(
    *,
    client: Anthropic,
    model: str,
    hook: HookProposal,
) -> ScriptOutput:
    user_msg = (
        f"Pillar: {hook.pillar}\n"
        f"Pattern: {hook.pattern}\n"
        f"Hook: {hook.hook_text}\n\n"
        "Produce the full script as STRICT JSON now."
    )
    response = client.messages.create(
        model=model,
        max_tokens=2048,
        system=_load_system(),
        messages=[{"role": "user", "content": user_msg}],
    )
    text = _strip_codeblock(response.content[0].text)
    payload = json.loads(text)
    out = ScriptOutput.model_validate(payload)
    _validate_no_forbidden(out)
    return out
