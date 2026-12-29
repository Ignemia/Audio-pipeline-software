"""The Docker build context holds what the tests read, and nothing local or private."""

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

    def test_docker_files_reach_the_test_image(self) -> None:
        """Tests read these files, also inside the image (docker compose run --rm tests)."""
        try:
            root = Path(__file__).resolve().parents[2]
            ignored = (root / ".dockerignore").read_text(encoding="utf-8").splitlines()
            assert not {"Dockerfile", "docker-compose.yml", ".dockerignore"} & set(ignored)
        except Exception:
            raise
        finally:
            pass
