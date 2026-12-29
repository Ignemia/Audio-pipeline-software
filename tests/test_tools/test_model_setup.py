"""Setup's model step: every catalog model is downloaded once and verified copies are kept."""

from pathlib import Path

import pytest

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    ModelAssetCatalog,
    ModelAssetId,
    ModelAssetLocator,
    ModelAssetSpec,
    OnnxSessionHost,
    PinnedModelFetcher,
)
from tests.support.stand_in_model_spec import StandInModelSpec
from tools.model_fetcher import ModelFetcherCli

PAYLOAD = b"pretend-onnx-bytes"


class TestModelSetup:
    """ModelFetcherCli.s_FetchMissing and s_Check over a stand-in catalog."""

    @staticmethod
    def c_Spec(model_id: str) -> ModelAssetSpec:
        """A small pinned model with invented addresses."""
        try:
            return StandInModelSpec.s_Make(model_id, PAYLOAD)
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

            assert ModelFetcherCli.s_Check() == ModelFetcherCli.EXIT_REQUIRED_MISSING
            assert ModelFetcherCli.s_FetchMissing(serve) == ModelFetcherCli.EXIT_READY
            assert len(asked) == 4
            assert (tmp_path / "dpdfnet8.onnx").read_bytes() == PAYLOAD
            assert (tmp_path / PinnedModelFetcher.SILERO_LICENSE_FILE_NAME).is_file()
            assert ModelFetcherCli.s_Check() == ModelFetcherCli.EXIT_READY
            assert ModelFetcherCli.s_FetchMissing(serve) == ModelFetcherCli.EXIT_READY
            assert len(asked) == 4
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("broken", "expected"),
        [
            (ModelAssetId.DPDFNET_8.value, ModelFetcherCli.EXIT_OPTIONAL_MISSING),
            (ModelAssetId.SILERO.value, ModelFetcherCli.EXIT_REQUIRED_MISSING),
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

            assert ModelFetcherCli.s_FetchMissing(serve) == expected
            assert not (tmp_path / f"{broken}.onnx").exists()
            assert len(PinnedModelFetcher.s_Missing()) == 1
        except Exception:
            raise
        finally:
            pass

    def test_verify_names_why_the_speech_model_cannot_be_used(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """A missing file and one that onnxruntime cannot open both stop setup, with the reason."""
        try:
            self.c_Install(monkeypatch, tmp_path)
            assert ModelFetcherCli.s_Verify() == ModelFetcherCli.EXIT_REQUIRED_MISSING
            assert "silero" in capsys.readouterr().err.lower()
            (tmp_path / "silero.onnx").write_bytes(PAYLOAD)
            reason = "DLL load failed while importing onnxruntime_pybind11_state"
            failed = ServiceResult.s_Err(reason, StatusCode.ERROR, False)
            monkeypatch.setattr(OnnxSessionHost, "m_load", lambda _host, _path: failed)
            assert ModelFetcherCli.s_Verify() == ModelFetcherCli.EXIT_REQUIRED_MISSING
            assert reason in capsys.readouterr().err
            opened = ServiceResult.s_Ok(True)
            monkeypatch.setattr(OnnxSessionHost, "m_load", lambda _host, _path: opened)
            assert ModelFetcherCli.s_Verify() == ModelFetcherCli.EXIT_READY
        except Exception:
            raise
        finally:
            pass

    def test_no_model_is_installed_without_its_licence(self, tmp_path: Path) -> None:
        """A licence text that cannot be saved ends the download of any model as failed."""
        try:
            spec = self.c_Spec(ModelAssetId.DPDFNET_8.value)

            def serve(url: str) -> bytes:
                """Serve everything but the licence."""
                if url == spec.m_license_url:
                    raise OSError("offline")
                return PAYLOAD

            result = PinnedModelFetcher(opener=serve).m_fetch(spec, tmp_path)
            assert result.m_is_err() and "offline" in result.m_get_message()
            assert not (tmp_path / spec.m_file_name).exists()
        except Exception:
            raise
        finally:
            pass

    def test_the_licence_is_saved_beside_the_model(self, tmp_path: Path) -> None:
        """The licence is asked for before the model, and both end up in the folder."""
        try:
            spec = self.c_Spec(ModelAssetId.DPDFNET_8.value)
            asked: list[str] = []

            def serve(url: str) -> bytes:
                """Record the address and hand out the pinned bytes."""
                asked.append(url)
                return PAYLOAD

            result = PinnedModelFetcher(opener=serve).m_fetch(spec, tmp_path)
            assert result.m_is_ok(), result.m_get_message()
            assert asked == [spec.m_license_url, spec.m_url]
            assert result.m_get_data() == str(tmp_path / spec.m_file_name)
            assert PinnedModelFetcher.c_LicensePath(spec, tmp_path).read_bytes() == PAYLOAD
        except Exception:
            raise
        finally:
            pass
