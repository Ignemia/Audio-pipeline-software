"""Single-flight background download of pinned models (explicit user action only)."""

import threading
from collections.abc import Callable
from functools import partial
from pathlib import Path

from src.api.api_response_keys import ApiResponseKeys
from src.api.http_server_constants import HttpServerConstants
from src.api.model_download_constants import ModelDownloadConstants
from src.api.model_download_record import ModelDownloadRecord, ModelDownloadState
from src.api.model_download_source import ModelDownloadSource
from src.common import AtomicFileWriter, WorkerThread
from src.diagnostics import LoggedFailure, RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    ModelAssetCatalog,
    ModelAssetId,
    ModelAssetLocator,
    ModelAssetSpec,
)


class ModelDownloadService:
    """Starts only when the user asks, never implicitly; the HTTP thread only reads state."""

    def __init__(
        self,
        sources: dict[str, ModelDownloadSource],
        stop_flag: threading.Event | None = None,
    ) -> None:
        """Bind how each downloadable model is fetched and loaded, by model id.

        stop_flag is what the fetchers look at to give up a running download.
        """
        try:
            self.__m_sources: dict[str, ModelDownloadSource] = dict(sources)
            self.__m_locator: ModelAssetLocator = ModelAssetLocator()
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_stop_flag: threading.Event = stop_flag or threading.Event()
            self.__m_is_closing: bool = False
            self.__m_thread: WorkerThread | None = None
            self.__m_records: dict[str, ModelDownloadRecord] = {}
        except Exception:
            raise
        finally:
            pass

    def __m_path_for(self, spec: ModelAssetSpec) -> str:
        """Return the file location of a model (its source may override it)."""
        try:
            source = self.__m_sources.get(spec.m_model_id)
            if source is not None and source.m_path:
                return source.m_path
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
                return found.m_as_error(False)
            if model_id not in self.__m_sources:
                return ServiceResult.s_Err(
                    ModelDownloadConstants.MSG_NO_FETCHER, StatusCode.ERROR, False
                )
            with self.__m_lock:
                if self.__m_is_closing:
                    return ServiceResult.s_Err(
                        HttpServerConstants.MSG_STOPPING, StatusCode.CONFLICT, False
                    )
                if any(record.m_state.m_is_active() for record in self.__m_records.values()):
                    return ServiceResult.s_Err(
                        ModelDownloadConstants.MSG_RUNNING, StatusCode.CONFLICT, False
                    )
                self.__m_stop_flag.clear()  # a cancelled download has ended by now
                self.__m_records[model_id] = ModelDownloadRecord(ModelDownloadState.RUNNING)
                self.__m_thread = WorkerThread(
                    ModelDownloadConstants.THREAD_NAME, partial(self.__m_run, spec)
                )
                started = self.__m_thread.m_start()
                if started.m_is_err():
                    raise RuntimeError(started.m_get_message())
            return ServiceResult.s_Ok(True, ModelDownloadConstants.MSG_STARTED)
        except Exception as exc:
            failure: ServiceResult[bool] = LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.API, data=False
            )
            with self.__m_lock:
                self.__m_records[model_id] = ModelDownloadRecord(
                    ModelDownloadState.FAILED, failure.m_get_message()
                )
            return failure
        finally:
            pass

    def __m_run(self, spec: ModelAssetSpec) -> bool:
        """Worker: fetch into the model directory and record DONE or FAILED."""
        model_id = spec.m_model_id
        try:
            source = self.__m_sources[model_id]
            folder = Path(self.__m_path_for(spec)).parent
            AtomicFileWriter.s_RemoveLeftovers(folder)
            res = source.m_fetch(folder)
            reload_res = None
            if res.m_is_ok() and source.m_on_complete is not None:
                reload_res = self.__m_reload(source.m_on_complete)
            if res.m_is_err():
                record = self.__m_describe_end(res.m_get_message())
            elif reload_res is None:
                record = ModelDownloadRecord(ModelDownloadState.DONE)
            else:
                record = ModelDownloadRecord(
                    ModelDownloadState.DONE,
                    "" if reload_res.m_is_ok() else reload_res.m_get_message(),
                    reload_res.m_is_ok(),
                )
            with self.__m_lock:
                self.__m_records[model_id] = record
            return res.m_is_ok()
        except Exception as exc:
            record = self.__m_describe_end(str(exc), exc)
            with self.__m_lock:
                self.__m_records[model_id] = record
            return False
        finally:
            pass

    def __m_describe_end(
        self, reason: str, exc: BaseException | None = None
    ) -> ModelDownloadRecord:
        """Return the record of a download without a file: cancelled as asked, or failed.

        The reason goes to the log; the page says what the user can do.
        """
        try:
            if self.__m_stop_flag.is_set() and not self.__m_is_closing:
                return ModelDownloadRecord()
            if not self.__m_stop_flag.is_set():
                RuntimeLog.s_Error(
                    ModelDownloadConstants.MSG_FAILED,
                    RuntimeEventCategory.API,
                    exc=exc,
                    reason=reason,
                )
            return ModelDownloadRecord(
                ModelDownloadState.FAILED, ModelDownloadConstants.MSG_FAILED
            )
        except Exception:
            return ModelDownloadRecord(
                ModelDownloadState.FAILED, ModelDownloadConstants.MSG_FAILED
            )
        finally:
            pass

    def __m_reload(
        self, reload_model: Callable[[], ServiceResult[bool]]
    ) -> ServiceResult[bool]:
        """Run the reload hook; a failure never turns a finished download into a failed one."""
        try:
            return reload_model()
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.API, data=False)
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the worker thread is alive."""
        try:
            thread = self.__m_thread
            return thread is not None and thread.m_is_running()
        except Exception:
            return False
        finally:
            pass

    def m_join(self, timeout_s: float) -> bool:
        """Wait for the worker to finish by itself; True when it has ended."""
        try:
            thread = self.__m_thread
            if thread is not None:
                thread.m_stop(max(0.0, timeout_s))  # the download never looks at the request
            return not self.m_is_running()
        except Exception:
            return False
        finally:
            pass

    def m_cancel(self, model_id: str) -> ServiceResult[bool]:
        """Ask a running download to end; the model is idle again as soon as its thread did.

        A file that is complete already is still saved and used.
        """
        try:
            with self.__m_lock:
                record = self.__m_records.get(model_id, ModelDownloadRecord())
                if not record.m_state.m_is_active():
                    return ServiceResult.s_Err(
                        ModelDownloadConstants.MSG_NOT_RUNNING, StatusCode.CONFLICT, False
                    )
                self.__m_records[model_id] = ModelDownloadRecord(ModelDownloadState.CANCELLING)
                self.__m_stop_flag.set()
            return ServiceResult.s_Ok(True, ModelDownloadConstants.MSG_CANCELLING)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.API, data=False)
        finally:
            pass

    def m_stop(self) -> bool:
        """Give up a running download for good (the app closes); True when it has ended.

        A file that is being written is still finished, so no half of it stays behind.
        """
        try:
            with self.__m_lock:  # a start either sees the flag or its thread is known here
                self.__m_is_closing = True
                self.__m_stop_flag.set()
            return self.m_join(ModelDownloadConstants.STOP_TIMEOUT_S)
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
                record = self.__m_records.get(model_id, ModelDownloadRecord())
            return {
                **spec.m_to_dict(),
                ApiResponseKeys.STATE: record.m_state.value,
                ApiResponseKeys.PRESENT: present,
                ApiResponseKeys.SHA256_OK: sha_ok,
                ApiResponseKeys.SIZE_BYTES: path.stat().st_size if present else 0,
                ApiResponseKeys.ERROR: record.m_error,
                ApiResponseKeys.LOADED: record.m_is_loaded,
                ApiResponseKeys.PATH: str(path),
            }
        except Exception as exc:
            raise RuntimeError(f"Model status unavailable: {exc}") from exc
        finally:
            pass
