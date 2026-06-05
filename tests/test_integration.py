"""Integration tests against a running cue-tts server.

Run the server in another terminal first:

    python -m cue_tts.main

Then:

    pytest -m integration
"""

from __future__ import annotations

import os
import shutil
import subprocess

import httpx
import pytest

DEFAULT_BASE_URL = os.getenv("CUE_TTS_BASE_URL", "http://127.0.0.1:7788")


def _server_is_running(base_url: str = DEFAULT_BASE_URL) -> bool:
    try:
        response = httpx.get(f"{base_url}/v1/health", timeout=2.0)
    except httpx.HTTPError:
        return False
    return response.status_code == 200 and response.json().get("status") == "ok"


pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def base_url() -> str:
    if not _server_is_running(DEFAULT_BASE_URL):
        pytest.skip(
            "cue-tts server is not running. Start it with: python -m cue_tts.main"
        )
    return DEFAULT_BASE_URL


def test_live_health(base_url: str) -> None:
    response = httpx.get(f"{base_url}/v1/health", timeout=5.0)
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["model"] == "supertonic-3"


def test_live_tts_writes_playable_wav(base_url: str, tmp_path) -> None:
    output_path = tmp_path / "live-sample.wav"
    response = httpx.post(
        f"{base_url}/v1/tts",
        json={
            "text": "This is a live Supertonic synthesis test from the Cue backend.",
            "voice": "M1",
            "lang": "na",
            "steps": 8,
            "response_format": "wav",
        },
        timeout=120.0,
    )
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("audio/")
    assert response.content[:4] == b"RIFF"

    output_path.write_bytes(response.content)
    assert output_path.stat().st_size > 1024

    if shutil.which("afplay"):
        subprocess.run(["afplay", str(output_path)], check=True, timeout=30)
