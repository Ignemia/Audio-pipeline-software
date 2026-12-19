"""Single-flight background download of the pinned Silero VAD model (explicit user action only)."""

import threading
from collections.abc import Callable
from pathlib import Path

from src.api.model_download_service.enums import ModelDownloadState
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate import ModelAssetLocator


class ModelDownloadService:
    """Never starts implicitly (user decision 20261206-015); the HTTP thread only reads state."""

    MSG_RUNNING: str = "A model download is already running"
    MSG_STARTED: str = "Model download started"
    MSG_NOT_LOADED: str = "Model downloaded; it loads at the next start"
    MSG_STATUS: str = "Silero model status"

    def __init__(
        self,
        fetch_fn: Callable[[Path], ServiceResult[str]],
        model_path: str | None = None,
        on_complete: Callable[[], ServiceResult[bool]] | None = None,
    ) -> None:
        """Bind the injected fetcher (verified, atomic), the model path and a reload hook."""
        try:
            self.__m_on_complete: Callable[[], ServiceResult[bool]] | None = on_complete
            self.__m_fetch: Callable[[Path], ServiceResult[str]] = fetch_fn
            self.__m_model_path: str = (
                model_path if model_path is not None else ModelAssetLocator.s_DefaultModelPath()
            )
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_thread: threading.Thread | None = None
            self.m_state: ModelDownloadState = ModelDownloadState.IDLE
            self.m_error: str = ""
            self.m_loaded: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Start the download thread; ERROR ('already running', HTTP 409) while one is active."""
        try:
            with self.__m_lock:
                if self.m_state == ModelDownloadState.RUNNING:
                    return ServiceResult.s_Err(self.MSG_RUNNING, StatusCode.CONFLICT, False)
                self.m_state = ModelDownloadState.RUNNING
                self.m_error = ""
                self.m_loaded = False
                self.__m_thread = threading.Thread(
                    target=self.__m_run, name="ResonantModelDownload", daemon=True
                )
                self.__m_thread.start()
            return ServiceResult.s_Ok(True, self.MSG_STARTED)
        except Exception as exc:
            with self.__m_lock:
                self.m_state = ModelDownloadState.FAILED
                self.m_error = str(exc)
            return ServiceResult.s_Err(
                f"Model download start failed: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def __m_run(self) -> bool:
        """Worker: fetch into the model directory and record DONE or FAILED."""
        try:
            res = self.__m_fetch(Path(self.__m_model_path).parent)
            reload_res = self.__m_reload() if res.m_is_ok() else res
            with self.__m_lock:
                if res.m_is_ok():
                    self.m_state = ModelDownloadState.DONE
                    self.m_loaded = reload_res.m_is_ok()
                    self.m_error = "" if self.m_loaded else reload_res.m_get_message()
                else:
                    self.m_state = ModelDownloadState.FAILED
                    self.m_error = res.m_get_message()
            return res.m_is_ok()
        except Exception as exc:
            with self.__m_lock:
                self.m_state = ModelDownloadState.FAILED
                self.m_error = str(exc)
            return False
        finally:
            pass

    def __m_reload(self) -> ServiceResult[bool]:
        """Run the reload hook; a failure never turns a finished download into a failed one."""
        try:
            if self.__m_on_complete is None:
                return ServiceResult.s_Err(self.MSG_NOT_LOADED, StatusCode.WARNING, False)
            return self.__m_on_complete()
        except Exception as exc:
            return ServiceResult.s_Err(f"Detector reload failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the worker thread is alive."""
        try:
            thread = self.__m_thread
            return thread is not None and thread.is_alive()
        except Exception:
            return False
        finally:
            pass

    def m_join(self, timeout_s: float) -> bool:
        """Wait for the worker to finish (tests and shutdown); True when it has ended."""
        try:
            thread = self.__m_thread
            if thread is not None:
                thread.join(max(0.0, timeout_s))
            return not self.m_is_running()
        except Exception:
            return False
        finally:
            pass

    def m_get_status_dict(self) -> dict[str, object]:
        """Return state, present, sha256_ok, size_bytes, error, loaded and path."""
        try:
            path = Path(self.__m_model_path)
            present = path.is_file()
            sha_ok = present and ModelAssetLocator().m_resolve(str(path)).m_is_ok()
            with self.__m_lock:
                state = self.m_state
                error = self.m_error
                loaded = self.m_loaded
            return {
                "state": state.value,
                "present": present,
                "sha256_ok": sha_ok,
                "size_bytes": path.stat().st_size if present else 0,
                "error": error,
                "loaded": loaded,
                "path": str(path),
            }
        except Exception:
            return {}
        finally:
            pass
