"""The Docker build context holds no local environment and no downloaded model."""

from pathlib import Path


class TestDockerContext:
    """Reads .dockerignore; no Docker needed."""

    def test_local_environments_and_models_stay_out(self) -> None:
        """Each is large or downloaded, and COPY . . would put it into the test image."""
        try:
            root = Path(__file__).resolve().parents[2]
            ignored = (root / ".dockerignore").read_text(encoding="utf-8").splitlines()
            assert {".venv", ".venv-train", ".venv-inworld", "assets/models"} <= set(ignored)
        except Exception:
            raise
        finally:
            pass
