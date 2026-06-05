from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pytest
from fastapi.testclient import TestClient
from supertonic.server.app import ServerState, create_app


@dataclass
class FakeStyle:
    name: str


class FakeTTS:
    sample_rate = 44_100
    voice_style_names = ["M1", "F1"]

    def get_voice_style(self, voice_name: str) -> FakeStyle:
        if voice_name not in self.voice_style_names:
            raise KeyError(voice_name)
        return FakeStyle(name=voice_name)

    def get_voice_style_from_path(self, path: str) -> FakeStyle:
        return FakeStyle(name=path)

    def synthesize(self, text: str, **kwargs: Any) -> tuple[np.ndarray, np.ndarray]:
        del kwargs
        # One second of silence at 44.1 kHz.
        samples = np.zeros((1, self.sample_rate), dtype=np.float32)
        duration = np.array([1.0], dtype=np.float32)
        assert text
        return samples, duration


@pytest.fixture
def client() -> TestClient:
    state = ServerState(model="supertonic-3", tts=FakeTTS())
    app = create_app(state=state)
    with TestClient(app) as test_client:
        yield test_client


def test_health_returns_ok(client: TestClient) -> None:
    response = client.get("/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["model"] == "supertonic-3"
    assert payload["sample_rate"] == 44_100
    assert payload["voices_loaded"] >= 2


def test_tts_returns_wav_bytes(client: TestClient) -> None:
    response = client.post(
        "/v1/tts",
        json={
            "text": "Hello from the Cue TTS backend.",
            "voice": "M1",
            "lang": "na",
            "steps": 8,
            "response_format": "wav",
        },
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("audio/")
    assert response.content[:4] == b"RIFF"
    assert "X-Audio-Duration" in response.headers
    assert response.headers["X-Sample-Rate"] == "44100"


def test_tts_rejects_unknown_voice(client: TestClient) -> None:
    response = client.post(
        "/v1/tts",
        json={"text": "Hello", "voice": "UNKNOWN", "lang": "na"},
    )
    assert response.status_code == 400
    payload = response.json()
    assert payload["error"]["code"] == "unknown_voice"


def test_tts_rejects_invalid_language(client: TestClient) -> None:
    response = client.post(
        "/v1/tts",
        json={"text": "Hello", "voice": "M1", "lang": "zz"},
    )
    assert response.status_code == 400
    payload = response.json()
    assert payload["error"]["code"] == "unsupported_lang"


def test_openai_compatible_speech_endpoint(client: TestClient) -> None:
    response = client.post(
        "/v1/audio/speech",
        json={
            "model": "supertonic-3",
            "input": "OpenAI-compatible endpoint check.",
            "voice": "F1",
            "response_format": "wav",
        },
    )
    assert response.status_code == 200
    assert response.content[:4] == b"RIFF"
