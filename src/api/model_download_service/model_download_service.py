"""Single-flight background download of pinned models (explicit user action only)."""

import threading
from collections.abc import Callable
from pathlib import Path

from src.api.model_download_constants import ModelDownloadConstants
from src.api.model_download_service.enums import ModelDownloadState
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    ModelAssetCatalog,
    ModelAssetId,
    ModelAssetLocator,
    ModelAssetSpec,
)


class ModelDownloadService:
    """Starts only when the user asks, never implicitly; the HTTP thread only reads state."""

    MSG_RUNNING: str = "A model download is already running"
    MSG_STARTED: str = "Model download started"
    MSG_NOT_LOADED: str = "Model downloaded; it loads at the next start"
    MSG_NO_FETCHER: str = "This model cannot be downloaded here"
    MSG_STATUS: str = "Model status"

    def __init__(
        self,
        fetch_model: Callable[[Path], ServiceResult[str]],
        model_path: str | None = None,
        on_complete: Callable[[], ServiceResult[bool]] | None = None,
        fetch_spec_file: Callable[[ModelAssetSpec, Path], ServiceResult[str]] | None = None,
    ) -> None:
        """Bind the Silero fetcher, its path and reload hook, and the fetcher for other models."""
        try:
            self.__m_on_complete: Callable[[], ServiceResult[bool]] | None = on_complete
            self.__m_fetch: Callable[[Path], ServiceResult[str]] = fetch_model
            self.__m_fetch_spec_file: (
                Callable[[ModelAssetSpec, Path], ServiceResult[str]] | None
            ) = fetch_spec_file
            self.__m_silero_path: str = model_path or ""
            self.__m_locator: ModelAssetLocator = ModelAssetLocator()
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_thread: threading.Thread | None = None
            self.__m_states: dict[str, ModelDownloadState] = {}
            self.__m_errors: dict[str, str] = {}
            self.__m_loaded: set[str] = set()
        except Exception:
            raise
        finally:
            pass

    def __m_path_for(self, spec: ModelAssetSpec) -> str:
        """Return the file location of a model (Silero may be overridden)."""
        try:
            if spec.m_model_id == ModelAssetId.SILERO.value and self.__m_silero_path:
                return self.__m_silero_path
            return ModelAssetLocator.s_PathFor(spec)
        except Exception:
            return ""
        finally:
            pass

    def m_start(self, model_id: str = ModelAssetId.SILERO.value) -> ServiceResult[bool]:
        """Start the download thread; CONFLICT while any download is running."""
        try:
            found = ModelAssetCatalog.s_Get(model_id)
            spec = found.m_get_data()
            if spec is None:
                return ServiceResult.s_Err(
                    found.m_get_message(), StatusCode.INVALID_PARAMETER, False
                )
            if model_id != ModelAssetId.SILERO.value and self.__m_fetch_spec_file is None:
                return ServiceResult.s_Err(self.MSG_NO_FETCHER, StatusCode.ERROR, False)
            with self.__m_lock:
                if ModelDownloadState.RUNNING in self.__m_states.values():
                    return ServiceResult.s_Err(self.MSG_RUNNING, StatusCode.CONFLICT, False)
                self.__m_states[model_id] = ModelDownloadState.RUNNING
                self.__m_errors[model_id] = ""
                self.__m_loaded.discard(model_id)
                self.__m_thread = threading.Thread(
                    target=self.__m_run,
                    args=(spec,),
                    name=ModelDownloadConstants.THREAD_NAME,
                    daemon=True,
                )
                self.__m_thread.start()
            return ServiceResult.s_Ok(True, self.MSG_STARTED)
        except Exception as exc:
            with self.__m_lock:
                self.__m_states[model_id] = ModelDownloadState.FAILED
                self.__m_errors[model_id] = str(exc)
            return ServiceResult.s_Err(
                f"Model download start failed: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def __m_run(self, spec: ModelAssetSpec) -> bool:
        """Worker: fetch into the model directory and record DONE or FAILED."""
        model_id = spec.m_model_id
        try:
            directory = Path(self.__m_path_for(spec)).parent
            if model_id == ModelAssetId.SILERO.value:
                res = self.__m_fetch(directory)
            elif self.__m_fetch_spec_file is not None:
                res = self.__m_fetch_spec_file(spec, directory)
            else:
                res = ServiceResult.s_Err(self.MSG_NO_FETCHER, StatusCode.ERROR, "")
            reload_res = None
            if res.m_is_ok() and model_id == ModelAssetId.SILERO.value:
                reload_res = self.__m_reload()
            with self.__m_lock:
                if res.m_is_err():
                    self.__m_states[model_id] = ModelDownloadState.FAILED
                    self.__m_errors[model_id] = res.m_get_message()
                else:
                    self.__m_states[model_id] = ModelDownloadState.DONE
                    if reload_res is not None and reload_res.m_is_ok():
                        self.__m_loaded.add(model_id)
                    elif reload_res is not None:
                        self.__m_errors[model_id] = reload_res.m_get_message()
            return res.m_is_ok()
        except Exception as exc:
            with self.__m_lock:
                self.__m_states[model_id] = ModelDownloadState.FAILED
                self.__m_errors[model_id] = str(exc)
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

    def m_get_status_dict(
        self, model_id: str = ModelAssetId.SILERO.value
    ) -> dict[str, object]:
        """Return the model facts plus state, presence, hash check, error and path."""
        try:
            spec = ModelAssetCatalog.s_Get(model_id).m_get_data()
            if spec is None:
                return {}
            path = Path(self.__m_path_for(spec))
            present = path.is_file()
            sha_ok = present and self.__m_locator.m_resolve(spec, str(path)).m_is_ok()
            with self.__m_lock:
                state = self.__m_states.get(model_id, ModelDownloadState.IDLE)
                error = self.__m_errors.get(model_id, "")
                loaded = model_id in self.__m_loaded
            return {
                **spec.m_to_dict(),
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
