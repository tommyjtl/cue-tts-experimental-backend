#!/usr/bin/env bash
set -euo pipefail

HOST="${CUE_TTS_HOST:-127.0.0.1}"
PORT="${CUE_TTS_PORT:-7788}"
BASE_URL="http://${HOST}:${PORT}"
OUT="${1:-/tmp/cue-tts-sample.wav}"

echo "Checking health at ${BASE_URL}/v1/health ..."
curl -fsS "${BASE_URL}/v1/health" | python -m json.tool

echo
echo "Synthesizing sample audio to ${OUT} ..."
curl -fsS \
  -X POST "${BASE_URL}/v1/tts" \
  -H 'content-type: application/json' \
  -d '{
    "text": "Hello from the Cue TTS backend. If you can hear this, curl synthesis works.",
    "voice": "M1",
    "lang": "na",
    "steps": 8,
    "response_format": "wav"
  }' \
  -o "${OUT}"

echo "Wrote ${OUT} ($(wc -c < "${OUT}") bytes)"

if command -v afplay >/dev/null 2>&1; then
  echo "Playing ${OUT} with afplay ..."
  afplay "${OUT}"
else
  echo "afplay not found; open ${OUT} manually to listen."
fi
