"""The Docker build context holds no local environment, no model and nothing private."""

from pathlib import Path


class TestDockerContext:
    """Reads .dockerignore; no Docker needed."""

    def test_local_environments_models_and_private_folders_stay_out(self) -> None:
        """COPY . . would put them into the image: large downloads, or the user's recordings."""
        try:
            root = Path(__file__).resolve().parents[2]
            ignored = (root / ".dockerignore").read_text(encoding="utf-8").splitlines()
            environments = {".venv", ".venv-train", ".venv-inworld", "assets/models"}
            private = {"recordings", "debug_probes", "user_data", "agent_memory", ".run"}
            assert environments | private <= set(ignored)
        except Exception:
            raise
        finally:
            pass
