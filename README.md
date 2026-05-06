# Cold Capital

Faceless YouTube Shorts pipeline. See `docs/superpowers/specs/2026-05-05-cold-capital-design.md`.

## Setup

1. Copy `.env.example` to `.env` and fill in API keys.
2. `uv sync`
3. Place `Inter-Black.ttf` and `Inter-Italic.ttf` in `assets/fonts/`.
4. Place `client_secret.json` (from Google Cloud Console) at the path in `.env`.
5. Run `uv run python -m coldcapital.orchestrator --help`.

## Notes

- `uv sync` will download PyTorch (~530 MB) as a transitive dependency of `openai-whisper`. This is a one-time download.
- `ffmpeg-python` (used for video metadata only) is unmaintained since 2019. Core video assembly uses `ffmpeg` via subprocess directly. Ensure `ffmpeg` is on your PATH.

## Common commands

- `uv run pytest -v` run tests
- `uv run python -m coldcapital.orchestrator new` start a new video
- `uv run python -m coldcapital.orchestrator upload <slug> --privacy private` upload a finished video
- `uv run python -m coldcapital.orchestrator list` show job history
