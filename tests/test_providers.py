from __future__ import annotations

import numpy as np
import pytest
from supertonic.server.app import ServerState

from cue_tts.providers import (
    COREML_PROVIDER,
    CPU_PROVIDER,
    configure_onnx_providers,
    detect_execution_providers,
)


def test_detect_execution_providers_prefers_coreml_when_available(monkeypatch):
    monkeypatch.setattr(
        "cue_tts.providers.available_onnx_providers",
        lambda: [CPU_PROVIDER, COREML_PROVIDER],
    )
    assert detect_execution_providers() == [COREML_PROVIDER, CPU_PROVIDER]


def test_detect_execution_providers_cpu_only_when_coreml_missing(monkeypatch):
    monkeypatch.setattr(
        "cue_tts.providers.available_onnx_providers",
        lambda: [CPU_PROVIDER],
    )
    assert detect_execution_providers() == [CPU_PROVIDER]


def test_configure_onnx_providers_patches_supertonic_config(monkeypatch):
    monkeypatch.setattr(
        "cue_tts.providers.detect_execution_providers",
        lambda: [COREML_PROVIDER, CPU_PROVIDER],
    )
    monkeypatch.setattr("cue_tts.providers.platform.machine", lambda: "arm64")
    monkeypatch.setattr("cue_tts.providers.sys.platform", "darwin")

    providers = configure_onnx_providers(require_coreml_on_apple_silicon=False)

    import supertonic.config as supertonic_config
    import supertonic.loader as supertonic_loader

    assert providers == [COREML_PROVIDER, CPU_PROVIDER]
    assert supertonic_config.DEFAULT_ONNX_PROVIDERS == [COREML_PROVIDER, CPU_PROVIDER]
    assert supertonic_loader.DEFAULT_ONNX_PROVIDERS == [COREML_PROVIDER, CPU_PROVIDER]


def test_configure_onnx_providers_requires_coreml_on_apple_silicon(monkeypatch):
    monkeypatch.setattr(
        "cue_tts.providers.detect_execution_providers",
        lambda: [CPU_PROVIDER],
    )
    monkeypatch.setattr("cue_tts.providers.platform.machine", lambda: "arm64")
    monkeypatch.setattr("cue_tts.providers.sys.platform", "darwin")

    with pytest.raises(RuntimeError, match="CoreMLExecutionProvider is required"):
        configure_onnx_providers(require_coreml_on_apple_silicon=True)
