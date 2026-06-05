"""Entry point for the Cue TTS backend."""

from __future__ import annotations

import argparse
import logging
import sys

from cue_tts.providers import configure_onnx_providers


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cue-tts",
        description="Run the Cue experimental Supertonic TTS HTTP server.",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Interface to bind (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=7788,
        help="Port to listen on (default: 7788)",
    )
    parser.add_argument(
        "--model",
        default="supertonic-3",
        help="Supertonic model to load (default: supertonic-3)",
    )
    parser.add_argument(
        "--log-level",
        default="info",
        choices=["critical", "error", "warning", "info", "debug", "trace"],
        help="Uvicorn log level (default: info)",
    )
    parser.add_argument(
        "--allow-cpu-only",
        action="store_true",
        help="Do not require CoreML on Apple Silicon (for debugging only).",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose Supertonic logging.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s: %(message)s",
    )

    try:
        providers = configure_onnx_providers(
            require_coreml_on_apple_silicon=not args.allow_cpu_only,
        )
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    try:
        import uvicorn
        from supertonic.server import create_app
    except ImportError:
        print(
            "Error: supertonic[serve] is required. Install with:\n"
            "  pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 1

    if args.host not in {"127.0.0.1", "localhost", "::1"}:
        print(
            f"Warning: binding to {args.host} exposes the server beyond loopback.",
            file=sys.stderr,
        )

    app = create_app(model=args.model)

    print(f"cue-tts listening on http://{args.host}:{args.port}")
    print(f"  docs:      http://{args.host}:{args.port}/docs")
    print(f"  health:    http://{args.host}:{args.port}/v1/health")
    print(f"  model:     {args.model}")
    print(f"  providers: {', '.join(providers)}")

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        log_level=args.log_level,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
