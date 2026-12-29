"""Global engine state, device/buffer reconfiguration, monitor, and loopback controller."""

import os
from collections.abc import Callable

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.audio_stream_constants import AudioStreamConstants
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.engine_control_controller.utils import (
    Api_Get_Present_Mic_Names,
    Api_Resolve_Input_Device,
)
from src.api.enums import HttpMethod
from src.api.settings_answer_builder import SettingsAnswerBuilder
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    BrowserAudioStreamService,
    BufferSizePreset,
    DeviceDiscoveryService,
    DualTrackRecorderService,
    INodeCommandExecutor,
    WasapiLoopbackConstants,
)
from src.config import (
    GlobalSettingsModel,
    NumericClampHelper,
    PipelineStateStoreService,
    RuntimeEnvironmentPolicy,
    SettingsJsonKeys,
    SettingsSchemaConstants,
)
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import NodeConfigMode, ServiceResult, StatusCode
from src.dsp_graph import AudioPipelineService, GraphConstants
from src.dsp_nodes.io_common import IoNodeParamKeys


class EngineControlController(BaseApiController):
    """Exposes GET /api/state, PUT /api/global, POST /api/monitor, POST /api/audio/loopback."""

    def __init__(
        self,
        engine: AudioEngineService,
        discovery: DeviceDiscoveryService,
        pipeline: AudioPipelineService,
        recorder: DualTrackRecorderService,
        browser_stream: BrowserAudioStreamService,
        state_store: PipelineStateStoreService | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        command_executor: INodeCommandExecutor | None = None,
        get_voice_delay_ms: Callable[[], ServiceResult[float]] | None = None,
        on_reconfigured: Callable[[], bool] | None = None,
    ) -> None:
        """Bind the services; get_voice_delay_ms returns the total delay of the voice.

        on_reconfigured runs after every engine reconfigure of this controller, so the output sinks
        (OutputRoutingController.m_apply_saved) follow a new buffer size.
        """
        try:
            self.__m_on_reconfigured: Callable[[], bool] | None = on_reconfigured
            self.__m_get_voice_delay_ms: Callable[[], ServiceResult[float]] | None = (
                get_voice_delay_ms
            )
            self.__m_engine: AudioEngineService = engine
            self.__m_executor: INodeCommandExecutor = (
                command_executor
                if command_executor is not None
                else engine.m_get_command_executor()
            )
            self.__m_discovery: DeviceDiscoveryService = discovery
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_recorder: DualTrackRecorderService = recorder
            self.__m_browser_stream: BrowserAudioStreamService = browser_stream
            self.__m_state_store: PipelineStateStoreService | None = state_store
            self.__m_env_policy: RuntimeEnvironmentPolicy = (
                env_policy if env_policy is not None else RuntimeEnvironmentPolicy()
            )
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register state, global settings, and monitoring toggle endpoints."""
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
                        HttpMethod.PUT,
                        ApiRouteConstants.ROUTE_GLOBAL,
                        self.m_update_global,
                        RuntimeEventCategory.SETTINGS,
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
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return unified engine, graph, audition, monitor stream, recorder, and settings state."""
        try:
            result: dict[str, object] = {
                ApiResponseKeys.ENGINE_STATUS: self.__m_engine.m_get_status().value,
                ApiResponseKeys.INSTANCE: os.getpid(),
                ApiResponseKeys.ENGINE_CONFIG: self.__m_engine.m_get_config().m_to_dict(),
                ApiResponseKeys.DSP_ERRORS: {
                    ApiResponseKeys.COUNT: self.__m_engine.m_get_dsp_error_count(),
                    ApiResponseKeys.LAST_ERROR: self.__m_engine.m_get_last_dsp_error(),
                },
                ApiResponseKeys.DSP_HEALTH: self.__m_engine.m_get_dsp_health(),
                ApiResponseKeys.LOOPBACK: (
                    self.__m_engine.m_get_loopback_service().m_get_status_dict()
                ),
                ApiResponseKeys.MONITOR_STREAM_URL: AudioStreamConstants.ROUTE_MONITOR_STREAM,
                ApiResponseKeys.MONITOR_MUTED_FOR_RECORDING: False,
                ApiResponseKeys.RECORDER_STATUS: self.__m_recorder.m_get_status().value,
                ApiResponseKeys.IS_RECORDING: self.__m_recorder.m_is_recording(),
                ApiResponseKeys.AUDITION: self.__m_pipeline.m_get_audition_selection().m_to_dict(),
                ApiResponseKeys.GRAPH: self.__m_pipeline.m_get_graph().m_to_topology_dict(),
                ApiResponseKeys.ENVIRONMENT: self.__m_env_policy.m_to_dict(
                    self.__m_pipeline.m_get_graph()
                ),
            }
            if self.__m_get_voice_delay_ms is not None:
                delay = self.__m_get_voice_delay_ms()
                if delay.m_is_ok():  # left out on an error: the page shows a dash
                    result[ApiResponseKeys.VOICE_DELAY_MS] = delay.m_get_data()
            if self.__m_state_store is not None:
                result[ApiResponseKeys.SETTINGS] = self.__m_state_store.m_get_state_dict()
                result = SettingsAnswerBuilder.s_WithStatus(self.__m_state_store, result)
            return ServiceResult.s_Ok(result, ControllerConstants.MSG_STATE_RETRIEVED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed to retrieve engine state: {exc}")
        finally:
            pass

    def m_apply_global_node_settings(
        self,
        dev_name: str | None,
        target_mode: NodeConfigMode | None,
    ) -> ServiceResult[bool]:
        """Apply input device name and app mode onto live nodes (runs on the DSP worker)."""
        try:
            graph = self.__m_pipeline.m_get_graph()
            if dev_name is not None:
                in_res = graph.m_get_node(GraphConstants.INPUT_NODE_ID)
                in_node = in_res.m_get_data()
                if in_res.m_is_ok() and in_node is not None:
                    in_node.m_set_parameter(IoNodeParamKeys.DEV, dev_name)
            if target_mode is not None:
                for node in graph.m_get_all_nodes():
                    node.m_set_config_mode(target_mode)
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(f"Global node settings apply failed: {exc}")
        finally:
            pass

    def __m_notify_reconfigured(self) -> ServiceResult[bool]:
        """Run the post-reconfigure hook (output sinks) when one is bound."""
        try:
            if self.__m_on_reconfigured is None or self.__m_on_reconfigured():
                return ServiceResult.s_Ok(True)
            return ServiceResult.s_Err(ControllerConstants.WARN_OUTPUTS, data=False)
        except Exception as exc:
            return ServiceResult.s_Err(f"{ControllerConstants.WARN_OUTPUTS}: {exc}", data=False)
        finally:
            pass

    def __m_reconfigure_engine(self, config: AudioEngineConfig) -> ServiceResult[bool]:
        """Reconfigure the engine and let the output sinks follow its buffer size.

        A sink fills to a target made from the buffer size it was opened with: too low for a larger
        buffer it runs dry in every block, too high for a smaller one it only adds delay. A sink
        that cannot reopen reports that in its own status and is retried by the reconnect pass.
        """
        try:
            result = self.__m_engine.m_reconfigure(config)
            if result.m_is_err():
                return result
            message = self.m_add_warnings(result.m_get_message(), self.__m_notify_reconfigured())
            return ServiceResult.s_Ok(True, message)
        except Exception as exc:
            return ServiceResult.s_Err(f"Engine reconfigure failed: {exc}", data=False)
        finally:
            pass

    def __m_revert_engine_config(self, prev_cfg: AudioEngineConfig) -> ServiceResult[bool]:
        """Compensate a reconfigure whose follow-up node apply failed."""
        try:
            reverted = self.__m_reconfigure_engine(prev_cfg)
            if reverted.m_is_ok():
                return reverted
            return ServiceResult.s_Err(
                ControllerConstants.WARN_NOT_REVERTED.format(reverted.m_get_message()), data=False
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                ControllerConstants.WARN_NOT_REVERTED.format(exc), data=False
            )
        finally:
            pass

    def __m_parse_buffer_preset(
        self, payload: dict[str, object]
    ) -> ServiceResult[BufferSizePreset | None]:
        """Return the sent buffer size preset, None when none was sent."""
        try:
            sent = (SettingsJsonKeys.BUFFER_ALIAS, SettingsJsonKeys.BUFFER_SIZE)
            if not any(key in payload for key in sent):
                return ServiceResult.s_Ok(None)
            raw_buf = payload.get(
                SettingsJsonKeys.BUFFER_ALIAS, payload.get(SettingsJsonKeys.BUFFER_SIZE)
            )
            parsed_buf = NumericClampHelper.s_ParseInt(raw_buf)
            preset = BufferSizePreset.s_FromInt(parsed_buf) if parsed_buf is not None else None
            if preset is None:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_BUFFER,
                    code=StatusCode.INVALID_PARAMETER,
                )
            return ServiceResult.s_Ok(preset)
        except Exception:
            raise
        finally:
            pass

    def __m_parse_app_mode(
        self, payload: dict[str, object]
    ) -> ServiceResult[NodeConfigMode | None]:
        """Return the sent app mode, None when none was sent."""
        try:
            if SettingsJsonKeys.APP_MODE not in payload:
                return ServiceResult.s_Ok(None)
            mode = GlobalSettingsModel.s_TryParseMode(payload[SettingsJsonKeys.APP_MODE])
            if mode is None:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_APP_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                )
            return ServiceResult.s_Ok(mode)
        except Exception:
            raise
        finally:
            pass

    def __m_apply_config(
        self,
        cur: AudioEngineConfig,
        new_cfg: AudioEngineConfig,
        dev_name: str | None,
        target_mode: NodeConfigMode | None,
    ) -> ServiceResult[str]:
        """Reconfigure the engine and set the nodes; the message is the one to answer with.

        A node that refuses puts the engine back on its former settings.
        """
        try:
            message = ControllerConstants.MSG_GLOBAL_UPDATED
            reconfigured = False
            if not new_cfg.m_equals_engine_settings(cur):
                reconf_res = self.__m_reconfigure_engine(new_cfg)
                if reconf_res.m_is_err():
                    return ServiceResult.s_Err(
                        reconf_res.m_get_message(), code=reconf_res.m_get_code()
                    )
                message = reconf_res.m_get_message()
                reconfigured = True

            if dev_name is None and target_mode is None:
                return ServiceResult.s_Ok(message)
            node_res = self.__m_executor.m_execute(
                lambda: self.m_apply_global_node_settings(dev_name, target_mode)
            )
            if node_res.m_is_err():
                message = node_res.m_get_message()
                if reconfigured:
                    message = self.m_add_warnings(message, self.__m_revert_engine_config(cur))
                return ServiceResult.s_Err(message, code=node_res.m_get_code())
            return ServiceResult.s_Ok(message)
        except Exception:
            raise
        finally:
            pass

    def __m_save_global(self, store_patch: dict[str, object]) -> ServiceResult[bool]:
        """Save the global settings; Ok when persistence is not bound."""
        try:
            if self.__m_state_store is None:
                return ServiceResult.s_Ok(False)
            store_res = self.__m_state_store.m_update_global_settings(store_patch)
            if store_res.m_is_err():
                return ServiceResult.s_Err(store_res.m_get_message(), code=store_res.m_get_code())
            return ServiceResult.s_Ok(True)
        except Exception:
            raise
        finally:
            pass

    def __m_describe_global(self) -> dict[str, object]:
        """Return the engine and, with persistence, the saved global settings and their state."""
        try:
            response_data: dict[str, object] = {
                ApiResponseKeys.ENGINE_STATUS: self.__m_engine.m_get_status().value,
                ApiResponseKeys.ENGINE_CONFIG: self.__m_engine.m_get_config().m_to_dict(),
            }
            if self.__m_state_store is not None:
                response_data[ApiResponseKeys.GLOBAL_SETTINGS] = (
                    self.__m_state_store.m_get_document_snapshot()
                    .m_get_global_settings()
                    .m_to_dict()
                )
                response_data = SettingsAnswerBuilder.s_WithStatus(
                    self.__m_state_store, response_data
                )
            return response_data
        except Exception:
            raise
        finally:
            pass

    def m_update_global(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Update global settings and reconfigure audio engine if stream settings changed."""
        try:
            cur = self.__m_engine.m_get_config()
            buffer_res = self.__m_parse_buffer_preset(payload)
            if buffer_res.m_is_err():
                return ServiceResult.s_Err(buffer_res.m_get_message(), buffer_res.m_get_code())
            mode_res = self.__m_parse_app_mode(payload)
            if mode_res.m_is_err():
                return ServiceResult.s_Err(mode_res.m_get_message(), mode_res.m_get_code())
            raw_monitor = payload.get(ApiResponseKeys.MONITOR_ENABLED, cur.m_is_monitor_enabled())
            if not isinstance(raw_monitor, bool):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_FLAG_NOT_BOOL.format(
                        field=ApiResponseKeys.MONITOR_ENABLED
                    ),
                    code=StatusCode.INVALID_PARAMETER,
                )
            sent_preset = buffer_res.m_get_data()
            target_mode = mode_res.m_get_data()

            mic_names = Api_Get_Present_Mic_Names(
                self.__m_pipeline.m_get_graph(), self.__m_state_store
            )
            device_res = Api_Resolve_Input_Device(self.__m_discovery, cur, payload, mic_names)
            device = device_res.m_get_data()
            if device is None:
                return ServiceResult.s_Err(device_res.m_get_message(), device_res.m_get_code())
            buffer_preset = sent_preset or cur.m_get_buffer_size_preset()
            device_changed = device.m_device_index != cur.m_get_input_device_index()
            recommended_buf = device.m_recommended_buffer
            if sent_preset is None and device_changed and recommended_buf is not None:
                buffer_preset = recommended_buf
            new_cfg = cur.m_with(
                input_device_index=device.m_device_index,
                input_sample_rate=device.m_sample_rate,
                buffer_size=buffer_preset,
                monitor_enabled=raw_monitor,
            )

            applied = self.__m_apply_config(cur, new_cfg, device.m_name, target_mode)
            if applied.m_is_err():
                return ServiceResult.s_Err(applied.m_get_message(), applied.m_get_code())

            store_patch: dict[str, object] = dict(payload)
            store_patch[SettingsJsonKeys.BUFFER_SIZE] = buffer_preset.value
            store_patch[SettingsJsonKeys.INPUT_DEVICE_INDEX] = device.m_device_index
            if device.m_name is not None:
                store_patch[SettingsJsonKeys.INPUT_DEVICE_NAME] = device.m_name
            if device.m_host_api is not None:
                store_patch[SettingsJsonKeys.INPUT_DEVICE_HOST_API] = device.m_host_api
            saved = self.__m_save_global(store_patch)
            if saved.m_is_err():
                return ServiceResult.s_Err(saved.m_get_message(), saved.m_get_code())

            return ServiceResult.s_Ok(self.__m_describe_global(), applied.m_get_data() or "")
        except Exception as exc:
            return ServiceResult.s_Err(f"Global settings update failed: {exc}")
        finally:
            pass

    def m_set_monitor(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Enable or disable live in-browser monitoring; boots audio engine if needed."""
        try:
            if SettingsJsonKeys.ENABLED not in payload or not isinstance(
                payload[SettingsJsonKeys.ENABLED], bool
            ):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_MONITOR_FLAG_REQ,
                    code=StatusCode.INVALID_PARAMETER,
                )
            enabled = bool(payload[SettingsJsonKeys.ENABLED])
            switched = self.__m_engine.m_set_monitoring_enabled(enabled)
            if switched.m_is_err():
                return ServiceResult.s_Err(switched.m_get_message(), code=switched.m_get_code())

            if enabled and not self.__m_engine.m_is_running():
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
                        self.__m_engine.m_get_config().m_is_monitor_enabled()
                    ),
                    ApiResponseKeys.ENGINE_STATUS: self.__m_engine.m_get_status().value,
                    ApiResponseKeys.STREAM_URL: AudioStreamConstants.ROUTE_MONITOR_STREAM,
                },
                ControllerConstants.MSG_MONITOR_UPDATED,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Monitor update failed: {exc}")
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
            res = self.__m_engine.m_set_loopback_target(raw_dev, raw_enabled)
            if res.m_is_err():
                return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code())
            return ServiceResult.s_Ok(
                self.__m_engine.m_get_loopback_service().m_get_status_dict(),
                res.m_get_message(),
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Loopback update failed: {exc}")
        finally:
            pass
