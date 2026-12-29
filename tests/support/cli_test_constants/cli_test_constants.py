"""Shared geometry and package names for CLI integration tests."""

from pathlib import Path


class CliTestConstants:
    """Shared test geometry and package names."""

    RATE: int = 48000
    SAMPLES: int = 24000
    ROOT: Path = Path(__file__).resolve().parents[3]
    # Every node package with a command line entry point, read from the sources.
    NODE_PACKAGES: tuple[str, ...] = tuple(
        sorted(
            init.parent.name
            for init in (ROOT / "src" / "dsp_nodes").glob("*/__init__.py")
            if '__name__ == "__main__"' in init.read_text(encoding="utf-8")
        )
    )
    # denoise needs a downloaded model; speech_gate renders in test_speech_gate_cli.py.
    NOT_RENDERED: tuple[str, ...] = ("denoise", "speech_gate")
    SUBPROCESS_TIMEOUT_S: int = 120
    ECHO_LEAD_DB: float = 3.0
