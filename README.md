# Cold Capital

A production-grade reference implementation of a multi-stage AI content pipeline orchestrated by the Anthropic Claude API. Generates faceless YouTube Shorts end-to-end: trend-driven ideation, structured script generation, voiceover, stock and AI b-roll, word-timed captions, video assembly, and YouTube upload.

Built as a portfolio piece to demonstrate patterns for production Claude SDK usage: structured JSON output contracts, Pydantic validation, content safety guards, resumable job state, and offline-testable stages.

## Highlights

- **Multi-stage Claude orchestration.** Two distinct Claude calls (ideation, script) with separate system prompts, max-token budgets, and validation contracts. Each stage is an isolated module with its own tests.
- **Structured outputs without tool-use overhead.** Claude returns strict JSON conforming to a Pydantic schema (`HookProposal`, `ScriptOutput`). Responses are stripped of optional markdown fences, parsed, and validated. Schema violations raise before downstream stages run.
- **Content safety as code.** A forbidden-phrase filter rejects clickbait slop ("INSANE", "you won't believe", "don't forget to like and subscribe") server-side after generation, not just in the system prompt. The same validator runs on hooks and on the final voiceover text.
- **Resumable state.** Every stage transition writes the job to a single JSON store keyed by slug. A failed run can be inspected, edited, and resumed without re-running paid Claude or TTS calls.
- **Fallback paths everywhere.** Optional AI b-roll (ComfyUI + Wan 2.1) wraps every call in try/except so a ComfyUI outage degrades to Pexels stock only. ffmpeg assembly is the primary path; MoviePy is the documented fallback.
- **Offline test coverage.** 49 tests across 13 modules run in 8 seconds with zero external calls. Anthropic, OpenAI, Pexels, ComfyUI, YouTube Data API, and Whisper are all mocked at the boundary.
- **Cost-aware.** A `DAILY_SPEND_CAP_USD` env var gates expensive stages. The whole pipeline runs ~$0.30 of Claude + $0.05 of OpenAI TTS per video at default models.

## Architecture

```
                              ┌──────────────────────┐
                              │   orchestrator.py    │
                              │  (resumable runner)  │
                              └──────────┬───────────┘
                                         │
        ┌────────────────────────────────┼────────────────────────────────┐
        ▼                                ▼                                ▼
  ┌───────────┐                  ┌───────────────┐               ┌──────────────┐
  │ ideation  │                  │    script     │               │  voiceover   │
  │ Claude    │ ─ HookProposal ─▶│  Claude       │── ScriptOut ─▶│  OpenAI TTS  │
  │ Sonnet 4.6│   (3 proposals)  │  Sonnet 4.6   │   (JSON)      │  tts-1-hd    │
  └───────────┘                  └───────────────┘               └──────┬───────┘
                                                                       │
        ┌──────────────────────────────────────────────────────────────┘
        ▼
  ┌──────────────┐    ┌────────────┐    ┌──────────────┐    ┌──────────┐
  │ visuals      │    │  captions  │    │   assemble   │    │  upload  │
  │ Pexels stock │──▶ │  Whisper   │──▶ │  ffmpeg      │──▶ │ YT v3 API│
  │ + ComfyUI/Wan│    │ word-level │    │  concat+burn │    │  OAuth   │
  └──────────────┘    └────────────┘    └──────────────┘    └──────────┘
```

State persists between stages in `data/state.json`. Any stage can be re-run independently against an existing job slug.

## Claude SDK patterns demonstrated

| Pattern | Where to look |
|---|---|
| System prompt loaded from versioned `.md` file | `coldcapital/stages/ideation.py`, `coldcapital/prompts/ideation.md` |
| Strict JSON contract with Pydantic validation | `coldcapital/models.py`, `coldcapital/stages/script.py` |
| Markdown codeblock stripping for robust parsing | `coldcapital/stages/ideation.py` |
| Post-generation safety filter | `coldcapital/stages/ideation.py` (`FORBIDDEN`) |
| Schema-validated dataflow between Claude calls | `HookProposal` flows from ideation into the script-stage user message |
| Few-shot exemplars composed at runtime | `coldcapital/stages/script.py` |

## Tech stack

| Layer | Tech |
|---|---|
| LLM orchestration | Anthropic Python SDK, Claude Sonnet 4.6 |
| TTS | OpenAI `tts-1-hd`, voice `onyx` |
| Stock footage | Pexels API |
| AI b-roll (optional) | ComfyUI + Wan 2.1 t2v over local HTTP |
| Captions | Whisper (word-level timestamps) |
| Assembly | ffmpeg (subprocess) |
| Upload | YouTube Data API v3 with OAuth resumable upload |
| State | JSON file, no DB |
| Runtime | Python 3.11+, `uv` |
| Validation | Pydantic v2 |
| Tests | pytest |

## Running the pipeline

```bash
uv sync
cp .env.example .env  # then fill in API keys
uv run python -m coldcapital.orchestrator new
uv run python -m coldcapital.orchestrator list
uv run python -m coldcapital.orchestrator upload <slug> --privacy private
```

The orchestrator prompts the operator to pick one of three Claude-generated hook proposals before proceeding to the script stage. The remaining stages run unattended and produce `data/videos/<slug>/final.mp4`.

## Running the tests

```bash
uv run pytest -v
# 49 passed in 8s
```

Tests are fully mocked: no API keys, no network, no GPU required.

## Repository layout

```
coldcapital/
├── orchestrator.py        # resumable CLI runner
├── config.py              # config + secret loader
├── logging_setup.py       # structured logger
├── models.py              # Pydantic schemas (HookProposal, ScriptOutput, VideoJob)
├── state.py               # JSON-backed job store
├── stages/
│   ├── ideation.py        # Claude: 3 hook proposals
│   ├── script.py          # Claude: full script with retention beats
│   ├── voiceover.py       # OpenAI TTS
│   ├── visuals_stock.py   # Pexels portrait clip fetcher
│   ├── visuals_ai.py      # ComfyUI Wan 2.1 client
│   ├── captions.py        # Whisper word-timed transcription + SRT writer
│   ├── assemble.py        # ffmpeg concat + caption burn-in
│   └── upload.py          # YouTube Data API v3 resumable upload
├── prompts/               # versioned system prompts
└── comfyui_workflows/     # ComfyUI workflow JSON
tests/                     # 49 tests, fully mocked
```

## Notes

- `uv sync` will download PyTorch (~530 MB) as a transitive dependency of `openai-whisper`. One-time.
- Core video assembly uses `ffmpeg` via subprocess directly. Ensure `ffmpeg` is on your PATH.
- Inter Black and Inter Italic TTFs must be placed in `assets/fonts/` for caption burn-in.

## License

MIT
