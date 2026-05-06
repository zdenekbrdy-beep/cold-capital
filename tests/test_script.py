import json
from unittest.mock import MagicMock
import pytest
from coldcapital.stages.script import generate_script
from coldcapital.models import HookProposal, ScriptOutput


@pytest.fixture
def sample_hook():
    return HookProposal(
        pillar="biases", pattern="naming_the_enemy_bias",
        hook_text="Your brain is wired to keep you broke.",
        rationale="."
    )


@pytest.fixture
def fake_client():
    client = MagicMock()
    payload = {
        "hook": "Your brain is wired to keep you broke. The bias is called hyperbolic discounting.",
        "beats": [
            {"text": "It values 100 today over 200 in a year.", "b_roll_keywords": ["dollars", "calendar"]},
            {"text": "Wealthy investors train against it.", "b_roll_keywords": ["library"]},
            {"text": "MIT shows it predicts poverty better than IQ.", "b_roll_keywords": ["brain"]},
        ],
        "punchline": "You are not bad with money. Your brain runs outdated software.",
        "loop": "Naming the bug is the first patch.",
        "b_roll_keywords": ["psychology", "wealth"],
        "caption_emphasis_words": ["broke", "MIT", "outdated software"],
    }
    fake_response = MagicMock()
    fake_response.content = [MagicMock(text=json.dumps(payload))]
    client.messages.create.return_value = fake_response
    return client


def test_generate_script_returns_validated_model(fake_client, sample_hook):
    out = generate_script(client=fake_client, model="claude-sonnet-4-6", hook=sample_hook)
    assert isinstance(out, ScriptOutput)
    assert len(out.beats) == 3
    assert out.punchline


def test_generate_script_rejects_forbidden(fake_client, sample_hook):
    fake_client.messages.create.return_value.content = [MagicMock(text=json.dumps({
        "hook": "INSANE truth about money.", "beats": [{"text": "x", "b_roll_keywords": []}],
        "punchline": "y", "loop": "z", "b_roll_keywords": [], "caption_emphasis_words": [],
    }))]
    with pytest.raises(ValueError, match="forbidden"):
        generate_script(client=fake_client, model="claude-sonnet-4-6", hook=sample_hook)


def test_generate_script_handles_codeblock(fake_client, sample_hook):
    valid_payload = {
        "hook": "A hook.", "beats": [{"text": "A beat.", "b_roll_keywords": []}],
        "punchline": "A punchline.", "loop": "A loop.",
        "b_roll_keywords": [], "caption_emphasis_words": [],
    }
    fake_client.messages.create.return_value.content = [
        MagicMock(text=f"```json\n{json.dumps(valid_payload)}\n```")
    ]
    out = generate_script(client=fake_client, model="claude-sonnet-4-6", hook=sample_hook)
    assert out.hook == "A hook."
