import os
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(autouse=True)
def fake_env(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-anthropic")
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai")
    monkeypatch.setenv("PEXELS_API_KEY", "test-pexels")
    monkeypatch.setenv("PIXABAY_API_KEY", "test-pixabay")
    monkeypatch.setenv("DAILY_SPEND_CAP_USD", "2.00")
    monkeypatch.setenv("COMFYUI_URL", "http://127.0.0.1:8188")
    monkeypatch.setenv("YOUTUBE_CLIENT_SECRET_PATH", "/tmp/fake_client_secret.json")
    monkeypatch.setenv("YOUTUBE_TOKEN_PATH", "/tmp/fake_youtube_token.json")
    yield
