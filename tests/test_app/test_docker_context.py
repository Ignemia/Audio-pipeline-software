"""The Docker build context holds what the tests read, and nothing local or private."""

import re
from pathlib import Path

from src.dsp_inference import InferenceConstants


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

    def test_the_image_builds_the_page_itself(self) -> None:
        """A build of the host would hide that the sources in the image do not build."""
        try:
            root = Path(__file__).resolve().parents[2]
            ignored = set((root / ".dockerignore").read_text(encoding="utf-8").splitlines())
            assert {"frontend/webapp/dist", "docs/plans/deck_data", "**/node_modules"} <= ignored
            assert {"frontend/.build", "docker-compose.override.yml"} <= ignored
            image = (root / "Dockerfile").read_text(encoding="utf-8")
            page_stage = image[image.index(" AS webapp") : image.index(" AS base")]
            workspaces = re.findall(r"(?m)^COPY (frontend/\S+)/package\.json ", page_stage)
            assert sorted(workspaces) == [
                "frontend/docs-deck",
                "frontend/shared",
                "frontend/webapp",
            ], "npm ci needs the package file of every workspace"
            assert "COPY --from=webapp /build/frontend/webapp/dist ./frontend/webapp/dist" in image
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

    def test_downloaded_models_live_in_a_volume(self) -> None:
        """A new image must not lose them; the volume takes its owner from the image folder."""
        try:
            root = Path(__file__).resolve().parents[2]
            compose = (root / "docker-compose.yml").read_text(encoding="utf-8")
            folder = f"/app/{InferenceConstants.MODEL_DIR_REL}"
            assert f"- &models-mount simply-voice-models:{folder}\n" in compose
            assert "- *models-mount\n" in compose[compose.index("\n  app-test-env:") :]
            assert "\n  simply-voice-models:\n" in compose[compose.index("\nvolumes:") :]
            image = (root / "Dockerfile").read_text(encoding="utf-8")
            assert folder in image[image.index("RUN useradd") : image.index("\nUSER ")]
        except Exception:
            raise
        finally:
            pass

    def test_checked_folders_come_from_the_host(self) -> None:
        """The tests compare these folders with src, so an old copy in the image fails them."""
        try:
            root = Path(__file__).resolve().parents[2]
            compose = (root / "docker-compose.yml").read_text(encoding="utf-8")
            services = re.split(r"(?m)^  (?=[a-z-]+:$)", compose[compose.index("\nservices:") :])
            tests, sca = (
                next(text for text in services if text.startswith(f"{name}:"))
                for name in ("tests", "sca")
            )
            folders = ("tools", "docs", "frontend/webapp", "frontend/shared", "frontend/docs-deck")
            for folder in folders:
                mount = re.search(rf"- &(\S+) \./{folder}:/app/{folder}:ro\n", tests)
                assert mount, folder
                assert f"- *{mount[1]}\n" in sca, folder
        except Exception:
            raise
        finally:
            pass
