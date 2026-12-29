"""ModelDownloadService: single-flight, atomic and never implicit (T-13001D-04..06)."""

import threading
from collections.abc import Callable
from pathlib import Path

from src.api import (
    HttpServerConstants,
    ModelDownloadService,
    ModelDownloadSource,
    ModelDownloadState,
)
from src.api.model_download_constants import ModelDownloadConstants
from src.dsp_core import ServiceResult
from src.dsp_inference import (
    InferenceConstants,
    ModelAssetCatalog,
    ModelAssetId,
    PinnedModelFetcher,
)
from tests.support.stand_in_model_spec import StandInModelSpec


class TestModelDownloadService:
    """The fetch runs on a worker thread and only touches the model directory on success."""

    @staticmethod
    def c_Silero(
        fetch: Callable[[Path], ServiceResult[str]],
        path: str,
        on_complete: Callable[[], ServiceResult[bool]] | None = None,
    ) -> ModelDownloadService:
        """Service that can download the Silero model to path."""
        try:
            source = ModelDownloadSource(fetch, path, on_complete)
            return ModelDownloadService({ModelAssetId.SILERO.value: source})
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Service(tmp_path: Path, payload: bytes, sha: str | None = None) -> ModelDownloadService:
        """Service with an injected opener: no network, pinned hash replaced by sha."""
        try:
            spec = StandInModelSpec.s_Make(
                ModelAssetId.SILERO.value,
                payload,
                InferenceConstants.SILERO_FILE_NAME,
                sha or "",
            )

            def fetch(dest: Path) -> ServiceResult[str]:
                """Fetch with a fake opener and a test pin."""
                return PinnedModelFetcher(lambda _u: payload).m_fetch(spec, dest)

            return TestModelDownloadService.c_Silero(
                fetch, str(tmp_path / "models" / InferenceConstants.SILERO_FILE_NAME)
            )
        except Exception:
            raise
        finally:
            pass

    def test_download_success_with_injected_opener(self, tmp_path: Path) -> None:
        """Fake opener: file written atomically, state DONE, status reports size."""
        try:
            svc = self.c_Service(tmp_path, b"onnx-bytes")
            assert svc.m_start().m_is_ok()
            assert svc.m_join(3.0)
            status = svc.m_get_status_dict()
            assert status["state"] == ModelDownloadState.DONE.value
            assert status["present"] is True and status["size_bytes"] == len(b"onnx-bytes")
            assert not list((tmp_path / "models").glob(".fetch-*"))
        except Exception:
            raise
        finally:
            pass

    def test_failure_leaves_no_partial_file(self, tmp_path: Path) -> None:
        """Wrong SHA: state FAILED, error text set, no model or partial file in the directory."""
        try:
            svc = self.c_Service(tmp_path, b"onnx-bytes", sha="0" * 64)
            assert svc.m_start().m_is_ok()
            assert svc.m_join(3.0)
            status = svc.m_get_status_dict()
            assert status["state"] == ModelDownloadState.FAILED.value
            assert status["error"]
            assert status["present"] is False
            left = {path.name for path in (tmp_path / "models").iterdir()}
            assert left <= {PinnedModelFetcher.SILERO_LICENSE_FILE_NAME}
        except Exception:
            raise
        finally:
            pass

    def test_second_start_while_running_is_rejected(self, tmp_path: Path) -> None:
        """While a download runs a second m_start returns the 'already running' error."""
        try:
            gate = threading.Event()

            def slow_fetch(_dest: Path) -> ServiceResult[str]:
                """Block until released."""
                gate.wait(3.0)
                return ServiceResult.s_Ok("x")

            svc = self.c_Silero(slow_fetch, str(tmp_path / "m" / "silero_vad.onnx"))
            assert svc.m_start().m_is_ok()
            second = svc.m_start()
            assert second.m_is_err() and "already running" in second.m_get_message().lower()
            gate.set()
            assert svc.m_join(3.0)
            assert svc.m_start().m_is_ok()
            svc.m_join(3.0)
        except Exception:
            raise
        finally:
            pass

    def test_stop_gives_up_the_running_download_for_good(self, tmp_path: Path) -> None:
        """The closing app must not be ended in the middle of a write."""
        try:
            stop_flag = threading.Event()
            begun = threading.Event()

            def fetch(_dest: Path) -> ServiceResult[str]:
                """Load until the service asks to stop."""
                begun.set()
                stopped = stop_flag.wait(30.0)
                return ServiceResult.s_Err("stopped" if stopped else "never stopped")

            source = ModelDownloadSource(fetch, str(tmp_path / "silero_vad.onnx"))
            svc = ModelDownloadService({ModelAssetId.SILERO.value: source}, stop_flag)
            assert svc.m_start().m_is_ok() and begun.wait(10.0)
            assert svc.m_stop()
            assert svc.m_get_status_dict()["error"] == "stopped"
            assert HttpServerConstants.MSG_STOPPING in svc.m_start().m_get_message()
        except Exception:
            raise
        finally:
            pass

    def test_a_cancelled_download_leaves_room_for_the_next(self, tmp_path: Path) -> None:
        """The model is idle again without an error, and the next download is not cancelled."""
        try:
            stop_flag, begun, may_end = threading.Event(), threading.Event(), threading.Event()
            seen: list[bool] = []

            def fetch(_dest: Path) -> ServiceResult[str]:
                """Load until the user cancels; the second time without a wait."""
                seen.append(stop_flag.is_set())
                if len(seen) > 1:
                    return ServiceResult.s_Ok("x")
                begun.set()
                cancelled = stop_flag.wait(30.0) and may_end.wait(30.0)
                return ServiceResult.s_Err("cancelled" if cancelled else "never cancelled")

            source = ModelDownloadSource(fetch, str(tmp_path / "silero_vad.onnx"))
            svc = ModelDownloadService({ModelAssetId.SILERO.value: source}, stop_flag)
            assert svc.m_cancel(ModelAssetId.SILERO.value).m_is_err()
            assert svc.m_start().m_is_ok() and begun.wait(10.0)
            assert svc.m_cancel(ModelAssetId.SILERO.value).m_is_ok()
            assert svc.m_get_status_dict()["state"] == ModelDownloadState.CANCELLING.value
            assert ModelDownloadConstants.MSG_RUNNING in svc.m_start().m_get_message()
            may_end.set()
            assert svc.m_join(10.0)
            status = svc.m_get_status_dict()
            assert (status["state"], status["error"]) == (ModelDownloadState.IDLE.value, "")
            assert svc.m_start().m_is_ok() and svc.m_join(10.0)
            assert svc.m_get_status_dict()["state"] == ModelDownloadState.DONE.value
            assert seen == [False, False]
        except Exception:
            raise
        finally:
            may_end.set()

    def test_nothing_is_started_implicitly(self, tmp_path: Path) -> None:
        """Constructing the service and reading status never runs the fetcher."""
        try:
            calls: list[Path] = []

            def fetch(dest: Path) -> ServiceResult[str]:
                """Record any call."""
                calls.append(dest)
                return ServiceResult.s_Ok("x")

            svc = self.c_Silero(fetch, str(tmp_path / "silero_vad.onnx"))
            assert svc.m_get_status_dict()["state"] == "idle"
            assert calls == [] and not svc.m_is_running()
        except Exception:
            raise
        finally:
            pass

    def test_on_complete_runs_only_after_a_successful_download(self, tmp_path: Path) -> None:
        """The detector reload hook fires once on success and never on failure."""
        try:
            calls: list[int] = []
            ok = self.c_Silero(
                lambda _d: ServiceResult.s_Ok("x"),
                str(tmp_path / "ok" / "silero_vad.onnx"),
                on_complete=lambda: ServiceResult.s_Ok(calls.append(1) is None),
            )
            assert ok.m_start().m_is_ok() and ok.m_join(3.0)
            bad = self.c_Silero(
                lambda _d: ServiceResult.s_Err("boom"),
                str(tmp_path / "bad" / "silero_vad.onnx"),
                on_complete=lambda: ServiceResult.s_Ok(calls.append(2) is None),
            )
            assert bad.m_start().m_is_ok() and bad.m_join(3.0)
            assert calls == [1]
            assert ok.m_get_status_dict()["loaded"] is True
            assert bad.m_get_status_dict()["error"] == "boom"
        except Exception:
            raise
        finally:
            pass

    def test_failed_reload_is_reported_as_downloaded_but_not_loaded(self, tmp_path: Path) -> None:
        """A missing onnxruntime or a busy DSP thread must not read as 'loaded'."""
        try:
            svc = self.c_Silero(
                lambda _d: ServiceResult.s_Ok("x"),
                str(tmp_path / "silero_vad.onnx"),
                on_complete=lambda: ServiceResult.s_Err("fallback detector still running"),
            )
            assert svc.m_start().m_is_ok() and svc.m_join(3.0)
            status = svc.m_get_status_dict()
            assert status["state"] == "done" and status["loaded"] is False
            assert status["error"] == "fallback detector still running"
        except Exception:
            raise
        finally:
            pass

    def test_raising_download_ends_as_failed_and_can_be_repeated(self, tmp_path: Path) -> None:
        """It must not stay "running", which would refuse every later download."""
        try:
            attempts: list[Path] = []

            def fetch(dest: Path) -> ServiceResult[str]:
                """Break the first time, like a connection that is cut."""
                attempts.append(dest)
                if len(attempts) == 1:
                    raise OSError("connection lost")
                return ServiceResult.s_Ok("x")

            svc = self.c_Silero(fetch, str(tmp_path / "silero_vad.onnx"))
            assert svc.m_start().m_is_ok() and svc.m_join(10.0)
            status = svc.m_get_status_dict()
            assert status["state"] == ModelDownloadState.FAILED.value
            assert status["error"] == "connection lost"
            assert svc.m_start().m_is_ok() and svc.m_join(10.0)
            status = svc.m_get_status_dict()
            assert status["state"] == ModelDownloadState.DONE.value and status["error"] == ""
        except Exception:
            raise
        finally:
            pass

    def test_model_without_a_fetcher_is_refused(self, tmp_path: Path) -> None:
        """The answer says so, and the model stays idle."""
        try:
            svc = self.c_Silero(lambda _d: ServiceResult.s_Ok("x"), str(tmp_path / "vad.onnx"))
            other = ModelAssetId.DPDFNET_2.value
            refused = svc.m_start(other)
            assert refused.m_is_err()
            assert refused.m_get_message() == ModelDownloadConstants.MSG_NO_FETCHER
            assert svc.m_get_status_dict(other)["state"] == ModelDownloadState.IDLE.value
            assert svc.m_is_running() is False
        except Exception:
            raise
        finally:
            pass

    def test_raising_reload_keeps_the_finished_download(self, tmp_path: Path) -> None:
        """The file is there, so the state is done; only the loading is reported as failed."""
        try:

            def reload_detectors() -> ServiceResult[bool]:
                """Break while the new model is loaded."""
                raise RuntimeError("damaged model")

            svc = self.c_Silero(
                lambda _d: ServiceResult.s_Ok("x"), str(tmp_path / "vad.onnx"), reload_detectors
            )
            assert svc.m_start().m_is_ok() and svc.m_join(10.0)
            status = svc.m_get_status_dict()
            assert status["state"] == ModelDownloadState.DONE.value
            assert status["loaded"] is False
            assert "damaged model" in str(status["error"])
        except Exception:
            raise
        finally:
            pass

    def test_licence_failure_installs_nothing_and_stays_retryable(self, tmp_path: Path) -> None:
        """The licence is fetched first, so no model is installed without it."""
        try:
            urls: list[str] = []

            def opener(url: str) -> bytes:
                """Time out on the licence."""
                urls.append(url)
                raise OSError("timeout")

            spec = ModelAssetCatalog.s_Get(ModelAssetId.SILERO).m_get_data()
            assert spec is not None
            res = PinnedModelFetcher(opener).m_fetch(spec, tmp_path)
            assert res.m_is_err() and urls == [spec.m_license_url]
            assert list(tmp_path.iterdir()) == []
        except Exception:
            raise
        finally:
            pass
