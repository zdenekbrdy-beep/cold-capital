from __future__ import annotations
import os
from pathlib import Path
from typing import Any
import yaml
from dotenv import load_dotenv

load_dotenv()


class ConfigError(RuntimeError):
    pass


def load_config(path: Path | str) -> dict[str, Any]:
    p = Path(path)
    if not p.exists():
        raise ConfigError(f"Config file not found: {p}")
    with p.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def get_secret(name: str) -> str:
    val = os.getenv(name)
    if not val:
        raise ConfigError(f"Missing required env var: {name}")
    return val
