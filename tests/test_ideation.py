import json
from unittest.mock import MagicMock
import pytest
from coldcapital.stages.ideation import generate_hooks
from coldcapital.models import HookProposal


@pytest.fixture
def fake_anthropic_client():
    client = MagicMock()
    fake_response = MagicMock()
    fake_response.content = [MagicMock(text=json.dumps({
        "proposals": [
            {"pillar": "biases", "pattern": "naming_the_enemy_bias",
             "hook_text": "Your brain is wired to keep you broke. The bias is called hyperbolic discounting.",
             "rationale": "Names a real cognitive bias and frames it as personal."},
            {"pillar": "habits", "pattern": "famous_person_secret_behavior",
             "hook_text": "Munger does one boring thing every morning. It is worth two billion.",
             "rationale": "Curiosity gap with credible figure."},
            {"pillar": "stories", "pattern": "story_cold_open",
             "hook_text": "In 1997 he refused 30 million. Today he is worth 80 billion.",
             "rationale": "Concrete numbers, mystery setup."},
        ]
    }))]
    client.messages.create.return_value = fake_response
    return client


def test_generate_hooks_returns_three(fake_anthropic_client):
    hooks = generate_hooks(client=fake_anthropic_client, model="claude-sonnet-4-6")
    assert len(hooks) == 3
    assert all(isinstance(h, HookProposal) for h in hooks)
    assert {h.pillar for h in hooks} >= {"biases", "habits", "stories"}


def test_generate_hooks_rejects_forbidden_phrases(fake_anthropic_client):
    fake_anthropic_client.messages.create.return_value.content = [MagicMock(text=json.dumps({
        "proposals": [
            {"pillar": "biases", "pattern": "x",
             "hook_text": "INSANE truth: you wont believe this.",
             "rationale": "."},
            {"pillar": "habits", "pattern": "x", "hook_text": "ok", "rationale": "."},
            {"pillar": "stories", "pattern": "x", "hook_text": "ok", "rationale": "."},
        ]
    }))]
    with pytest.raises(ValueError, match="forbidden"):
        generate_hooks(client=fake_anthropic_client, model="claude-sonnet-4-6")


def test_generate_hooks_handles_markdown_codeblock(fake_anthropic_client):
    payload = json.dumps({"proposals": [
        {"pillar": "biases", "pattern": "x", "hook_text": "ok one.", "rationale": "."},
        {"pillar": "habits", "pattern": "x", "hook_text": "ok two.", "rationale": "."},
        {"pillar": "stories", "pattern": "x", "hook_text": "ok three.", "rationale": "."},
    ]})
    fake_anthropic_client.messages.create.return_value.content = [
        MagicMock(text=f"```json\n{payload}\n```")
    ]
    hooks = generate_hooks(client=fake_anthropic_client, model="claude-sonnet-4-6")
    assert len(hooks) == 3


def test_generate_hooks_rejects_wrong_count(fake_anthropic_client):
    fake_anthropic_client.messages.create.return_value.content = [MagicMock(text=json.dumps({
        "proposals": [
            {"pillar": "biases", "pattern": "x", "hook_text": "just one.", "rationale": "."},
        ]
    }))]
    with pytest.raises(ValueError, match="expected 3"):
        generate_hooks(client=fake_anthropic_client, model="claude-sonnet-4-6")
