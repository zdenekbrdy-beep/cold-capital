from pathlib import Path
import pytest
from coldcapital.config import load_config, get_secret, ConfigError


def test_load_config_returns_channel_name(repo_root: Path):
    cfg = load_config(repo_root / "config.yaml")
    assert cfg["channel"]["name"] == "Cold Capital"
    assert cfg["video"]["fps"] == 30


def test_get_secret_returns_env_value():
    assert get_secret("ANTHROPIC_API_KEY") == "test-anthropic"


def test_get_secret_missing_raises(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ConfigError, match="ANTHROPIC_API_KEY"):
        get_secret("ANTHROPIC_API_KEY")


def test_load_config_missing_file_raises():
    with pytest.raises(ConfigError, match="not found"):
        load_config("/nonexistent/path/config.yaml")
