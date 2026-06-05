"""ONNX Runtime execution provider selection for Apple Silicon."""

from __future__ import annotations

import logging
import platform
import sys

import onnxruntime as ort

logger = logging.getLogger(__name__)

COREML_PROVIDER = "CoreMLExecutionProvider"
CPU_PROVIDER = "CPUExecutionProvider"


def available_onnx_providers() -> list[str]:
    """Return ONNX Runtime providers reported by the current install."""
    return list(ort.get_available_providers())


def detect_execution_providers() -> list[str]:
    """Prefer CoreML on Apple Silicon, with CPU as ONNX fallback."""
    available = set(available_onnx_providers())
    if COREML_PROVIDER in available:
        return [COREML_PROVIDER, CPU_PROVIDER]
    return [CPU_PROVIDER]


def configure_onnx_providers(*, require_coreml_on_apple_silicon: bool = True) -> list[str]:
    """Patch supertonic's default ONNX providers before any model load.

    Args:
        require_coreml_on_apple_silicon: When True, exit with an error on arm64
            macOS if CoreML is unavailable.

    Returns:
        The provider list written into ``supertonic.config.DEFAULT_ONNX_PROVIDERS``.
    """
    providers = detect_execution_providers()
    machine = platform.machine().lower()
    is_apple_silicon = sys.platform == "darwin" and machine in {"arm64", "aarch64"}

    if require_coreml_on_apple_silicon and is_apple_silicon and COREML_PROVIDER not in providers:
        raise RuntimeError(
            "CoreMLExecutionProvider is required on Apple Silicon but is not available. "
            f"Installed ONNX Runtime providers: {available_onnx_providers()}. "
            "Reinstall onnxruntime in this virtualenv and try again."
        )

    import supertonic.config as supertonic_config

    # Mutate the existing list in place. Supertonic's loader imports
    # DEFAULT_ONNX_PROVIDERS by value at module import time, so reassigning
    # the config name would not propagate to already-imported modules.
    supertonic_config.DEFAULT_ONNX_PROVIDERS.clear()
    supertonic_config.DEFAULT_ONNX_PROVIDERS.extend(providers)
    logger.info("Using ONNX execution providers: %s", providers)
    return list(providers)
