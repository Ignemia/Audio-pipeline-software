"""Engine state, monitor and loopback controller."""

import threading
from collections.abc import Callable

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.audio_stream_constants import AudioStreamConstants
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.engine_state_report import EngineStateReport
from src.api.enums import HttpMethod
from src.audio import (
    AudioEngineConstants,
    AudioEngineService,
    AudioEngineStatus,
    DualTrackRecorderService,
    LoopbackTarget,
    WasapiLoopbackConstants,
)
from src.config import ISettingsReader, RuntimeEnvironmentPolicy, SettingsJsonKeys
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioPipelineService


class EngineControlController(BaseApiController):
    """Exposes GET /api/state, POST /api/monitor and POST /api/audio/loopback."""

    def __init__(
        self,
        engine: AudioEngineService,
        pipeline: AudioPipelineService,
        recorder: DualTrackRecorderService,
        state_store: ISettingsReader | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        get_voice_delays: Callable[[], ServiceResult[dict[str, object]]] | None = None,
        *,
        write_lock: threading.RLock,
    ) -> None:
        """Bind the services; get_voice_delays returns the delay fields of the state.

        write_lock is shared with everything that opens or renumbers sound devices, so no start
        meets a device scan.
        """
        try:
            self.__m_write_lock: threading.RLock = write_lock
            self.__m_engine: AudioEngineService = engine
            self.__m_report: EngineStateReport = EngineStateReport(
                engine, pipeline, recorder, state_store, env_policy, get_voice_delays
            )
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register state, monitoring and loopback endpoints."""
        try:
            return self.m_register_all(
                router,
                (
                    ApiRoute(
                        HttpMethod.GET,
                        ApiRouteConstants.ROUTE_STATE,
                        self.m_get_state,
                        RuntimeEventCategory.API,
                        is_polled=True,
                    ),
                    ApiRoute(
                        HttpMethod.POST,
                        ApiRouteConstants.ROUTE_MONITOR,
                        self.m_set_monitor,
                        RuntimeEventCategory.DEVICE,
                    ),
                    ApiRoute(
                        HttpMethod.POST,
                        ApiRouteConstants.ROUTE_AUDIO_LOOPBACK,
                        self.m_set_loopback,
                        RuntimeEventCategory.DEVICE,
                    ),
                ),
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_state(
        self, _params: dict[str, str], _payload: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
        """Return unified engine, graph, audition, monitor stream, recorder, and settings state."""
        try:
            return ServiceResult.s_Ok(
                self.__m_report.m_describe(), ControllerConstants.MSG_STATE_RETRIEVED
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.API)
        finally:
            pass

    def m_set_monitor(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Enable or disable live in-browser monitoring; boots audio engine if needed.

        With a lost microphone the monitor stays on and is heard as soon as it is back.
        """
        try:
            if SettingsJsonKeys.ENABLED not in payload or not isinstance(
                payload[SettingsJsonKeys.ENABLED], bool
            ):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_MONITOR_FLAG_REQ,
                    code=StatusCode.INVALID_PARAMETER,
                )
            enabled = bool(payload[SettingsJsonKeys.ENABLED])
            with self.__m_write_lock:
                switched = self.__m_engine.m_set_monitoring_enabled(enabled)
                if switched.m_is_err():
                    return switched.m_as_error()

                status = self.__m_engine.m_get_status()
                is_waiting = enabled and status == AudioEngineStatus.INPUT_LOST
                if enabled and not is_waiting and status != AudioEngineStatus.RUNNING:
                    start_res = self.__m_engine.m_start()
                    if start_res.m_is_err():
                        undone = self.__m_engine.m_set_monitoring_enabled(False)
                        return ServiceResult.s_Err(
                            self.m_add_warnings(start_res.m_get_message(), undone),
                            code=start_res.m_get_code(),
                        )

                return ServiceResult.s_Ok(
                    {
                        ApiResponseKeys.MONITOR_ENABLED: (
                            self.__m_engine.m_get_config().m_monitor_enabled
                        ),
                        ApiResponseKeys.ENGINE_STATUS: self.__m_engine.m_get_status().value,
                        ApiResponseKeys.STREAM_URL: AudioStreamConstants.ROUTE_MONITOR_STREAM,
                    },
                    AudioEngineConstants.MSG_WAITING_FOR_INPUT
                    if is_waiting
                    else ControllerConstants.MSG_MONITOR_UPDATED,
                )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.API)
        finally:
            pass

    def m_set_loopback(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Switch or toggle speaker loopback capture target via POST /api/audio/loopback."""
        try:
            raw_dev = payload.get(
                ApiResponseKeys.DEVICE_ID, WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
            )
            if not isinstance(raw_dev, str):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_DEVICE_ID_STR_REQ,
                    code=StatusCode.INVALID_PARAMETER,
                )
            raw_enabled = payload.get(SettingsJsonKeys.ENABLED, True)
            if not isinstance(raw_enabled, bool):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_MONITOR_FLAG_REQ,
                    code=StatusCode.INVALID_PARAMETER,
                )
            res = self.__m_engine.m_set_loopback_target(
                LoopbackTarget(m_device=raw_dev, m_should_run=raw_enabled)
            )
            if res.m_is_err():
                return res.m_as_error()
            return ServiceResult.s_Ok(
                self.__m_engine.m_get_loopback_service().m_get_status_dict(),
                res.m_get_message(),
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.API)
        finally:
            pass
