"""Setup's model step: every catalog model is downloaded once and verified copies are kept."""

import hashlib
from pathlib import Path

import pytest

from src.dsp_inference import (
    ModelAssetCatalog,
    ModelAssetId,
    ModelAssetLocator,
    ModelAssetSpec,
)
from tools.model_fetcher import PinnedModelFetcher

PAYLOAD = b"pretend-onnx-bytes"


class TestModelSetup:
    """PinnedModelFetcher.s_FetchMissing and s_Check over a stand-in catalog."""

    @staticmethod
    def c_Spec(model_id: str) -> ModelAssetSpec:
        """A small pinned model with invented addresses."""
        try:
            return ModelAssetSpec(
                model_id,
                model_id,
                f"{model_id}.onnx",
                f"https://example.invalid/{model_id}.onnx",
                hashlib.sha256(PAYLOAD).hexdigest(),
                len(PAYLOAD),
                "MIT",
                f"https://example.invalid/{model_id}-license",
                True,
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Install(monkeypatch: pytest.MonkeyPatch, folder: Path) -> bool:
        """Point the model folder at a temporary one and list two stand-in models."""
        try:
            specs = (
                TestModelSetup.c_Spec(ModelAssetId.DPDFNET_8.value),
                TestModelSetup.c_Spec(ModelAssetId.SILERO.value),
            )
            monkeypatch.setattr(ModelAssetCatalog, "s_All", staticmethod(lambda: specs))
            monkeypatch.setattr(ModelAssetLocator, "s_ModelDir", staticmethod(lambda: str(folder)))
            return True
        except Exception:
            raise
        finally:
            pass

    def test_fetches_what_is_missing_and_keeps_verified_files(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """A first run downloads every model with its licence, a second one downloads nothing."""
        try:
            self.c_Install(monkeypatch, tmp_path)
            asked: list[str] = []

            def serve(url: str) -> bytes:
                """Record the address and hand out the pinned bytes."""
                asked.append(url)
                return PAYLOAD

            assert PinnedModelFetcher.s_Check() == PinnedModelFetcher.EXIT_REQUIRED_MISSING
            assert PinnedModelFetcher.s_FetchMissing(serve) == PinnedModelFetcher.EXIT_READY
            assert len(asked) == 4
            assert (tmp_path / "dpdfnet8.onnx").read_bytes() == PAYLOAD
            assert (tmp_path / PinnedModelFetcher.SILERO_LICENSE_FILE_NAME).is_file()
            assert PinnedModelFetcher.s_Check() == PinnedModelFetcher.EXIT_READY
            assert PinnedModelFetcher.s_FetchMissing(serve) == PinnedModelFetcher.EXIT_READY
            assert len(asked) == 4
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("broken", "expected"),
        [
            (ModelAssetId.DPDFNET_8.value, PinnedModelFetcher.EXIT_OPTIONAL_MISSING),
            (ModelAssetId.SILERO.value, PinnedModelFetcher.EXIT_REQUIRED_MISSING),
        ],
    )
    def test_exit_code_tells_setup_which_failure_it_can_live_with(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        broken: str,
        expected: int,
    ) -> None:
        """A failed denoise model is a warning, a failed speech model stops setup."""
        try:
            self.c_Install(monkeypatch, tmp_path)

            def serve(url: str) -> bytes:
                """Fail the one broken model, serve everything else."""
                if url.endswith(f"{broken}.onnx"):
                    raise OSError("offline")
                return PAYLOAD

            assert PinnedModelFetcher.s_FetchMissing(serve) == expected
            assert not (tmp_path / f"{broken}.onnx").exists()
            assert len(PinnedModelFetcher.s_Missing()) == 1
        except Exception:
            raise
        finally:
            pass
