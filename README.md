# cue-tts-backend-experiment

Experimental local HTTP backend for [Supertonic](https://github.com/supertone-inc/supertonic) TTS, intended for use with the Cue macOS app.

This repo is a thin launcher around Supertonic's built-in FastAPI server. It configures ONNX Runtime to prefer **CoreML on Apple Silicon** before models load.

## Requirements

- macOS with Apple Silicon recommended
- Python 3.12+ (3.14 works if your wheels install cleanly)
- Network access on first run to download Supertonic model assets (~400 MB)

## Setup

```bash
cd /Users/tommyjtl/Documents/Projects/cue-tts-backend-experiment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run the server

```bash
source .venv/bin/activate
python -m cue_tts.main
```

Or:

```bash
chmod +x scripts/run.sh scripts/check.sh
./scripts/run.sh
```

Defaults:

- Host: `127.0.0.1`
- Port: `7788`
- Model: `supertonic-3`

Startup logs include the ONNX execution providers in use. On Apple Silicon you should see `CoreMLExecutionProvider`.

## Try it with curl

Health check:

```bash
curl -s http://127.0.0.1:7788/v1/health | python -m json.tool
```

Synthesize WAV:

```bash
curl -X POST http://127.0.0.1:7788/v1/tts \
  -H 'content-type: application/json' \
  -d '{
    "text": "Hello from curl.",
    "voice": "M1",
    "lang": "na",
    "steps": 8,
    "response_format": "wav"
  }' \
  -o /tmp/cue-tts.wav

afplay /tmp/cue-tts.wav
```

Or use the helper script:

```bash
./scripts/check.sh /tmp/cue-tts.wav
```

Interactive API docs: http://127.0.0.1:7788/docs

## API surface

Uses Supertonic's native server routes:

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/v1/health` | Readiness check |
| POST | `/v1/tts` | Native synthesis |
| POST | `/v1/audio/speech` | OpenAI-compatible alias |
| GET | `/docs` | OpenAPI UI |

For unknown input language, use `"lang": "na"`.

## Tests

Fast unit/API tests (mocked TTS, no model download):

```bash
pytest -m "not integration"
```

Integration tests against a running server (start `python -m cue_tts.main` first):

```bash
pytest -m integration
```

Optional env override:

```bash
CUE_TTS_BASE_URL=http://127.0.0.1:7788 pytest -m integration
```

## CLI options

```bash
python -m cue_tts.main --help
```

Useful flags:

- `--port 7788`
- `--model supertonic-3`
- `--verbose` — more Supertonic logging
- `--allow-cpu-only` — skip CoreML requirement on Apple Silicon (debug only)

## Notes

- First startup downloads model assets from Hugging Face.
- Synthesis is serialized to one request at a time inside Supertonic's server.
- This backend binds to loopback by default and exposes no auth layer.
