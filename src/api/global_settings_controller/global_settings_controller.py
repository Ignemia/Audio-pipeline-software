"""PUT /api/global: microphone, buffer size, monitor flag and app mode."""

import threading
from collections.abc import Callable
from dataclasses import replace

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.api.global_settings_controller.utils import (
    Api_Get_Present_Mic,
    Api_Parse_App_Mode,
    Api_Resolve_Input_Device,
)
from src.api.speaker_capture_switch import SpeakerCaptureSwitch
from src.audio import (
    AudioEngineConfig,
    AudioEngineService,
    BufferSizePreset,
    DeviceDiscoveryService,
    INodeCommandExecutor,
)
from src.config import (
    ISettingsDocumentStore,
    NumericClampHelper,
    SettingsAnswerBuilder,
    SettingsDocumentEditor,
    SettingsJsonKeys,
    SettingsSaving,
    SettingsSchemaConstants,
)
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import AudioNode, NodeConfigMode, ServiceResult, StatusCode
from src.dsp_graph import AudioPipelineService, GraphConstants
from src.dsp_nodes.io_common import IoNodeParamKeys


class GlobalSettingsController(BaseApiController):
    """Exposes PUT /api/global."""

    def __init__(
        self,
        engine: AudioEngineService,
        discovery: DeviceDiscoveryService,
        pipeline: AudioPipelineService,
        speaker_capture: SpeakerCaptureSwitch,
        state_store: ISettingsDocumentStore | None = None,
        command_executor: INodeCommandExecutor | None = None,
        on_reconfigured: Callable[[], bool] | None = None,
        *,
        write_lock: threading.RLock,
    ) -> None:
        """Bind the services of a change of the global settings.

        on_reconfigured runs after every engine reconfigure of this controller, so the output sinks
        (OutputRoutingService.m_apply_saved) follow a new buffer size. write_lock is shared with
        everything that opens or renumbers sound devices, so no start meets a device scan.
        """
        try:
            self.__m_on_reconfigured: Callable[[], bool] | None = on_reconfigured
            self.__m_write_lock: threading.RLock = write_lock
            self.__m_engine: AudioEngineService = engine
            self.__m_executor: INodeCommandExecutor = (
                command_executor
                if command_executor is not None
                else engine.m_get_command_executor()
            )
            self.__m_discovery: DeviceDiscoveryService = discovery
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_speaker_capture: SpeakerCaptureSwitch = speaker_capture
            self.__m_state_store: ISettingsDocumentStore | None = state_store
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register the global settings endpoint."""
        try:
            return self.m_register_all(
                router,
                (
                    ApiRoute(
                        HttpMethod.PUT,
                        ApiRouteConstants.ROUTE_GLOBAL,
                        self.m_update_global,
                        RuntimeEventCategory.SETTINGS,
                    ),
                ),
            )
        except Exception:
            return False
        finally:
            pass

    def m_apply_global_node_settings(
        self,
        dev_name: str | None,
        target_mode: NodeConfigMode | None,
    ) -> ServiceResult[bool]:
        """Apply input device name and app mode onto live nodes (runs on the DSP worker).

        A node that refuses puts the ones that already changed back.
        """
        try:
            graph = self.__m_pipeline.m_get_graph()
            former_name: object = None
            in_node = None
            if dev_name is not None:
                in_node = graph.m_get_node(GraphConstants.INPUT_NODE_ID).m_get_data()
                if in_node is not None:
                    former_name = in_node.m_get_all_parameters().get(IoNodeParamKeys.DEV)
                    named = in_node.m_set_parameter(IoNodeParamKeys.DEV, dev_name)
                    if named.m_is_err():
                        return named
            if target_mode is None:
                return ServiceResult.s_Ok(True)
            changed: list[tuple[AudioNode, NodeConfigMode]] = []
            for node in graph.m_get_all_nodes():
                changed.append((node, node.m_get_config_mode()))
                if not node.m_set_config_mode(target_mode):
                    message = ControllerConstants.MSG_MODE_REFUSED.format(node.m_get_name())
                    stuck: list[str] = []
                    if in_node is not None and former_name is not None:
                        put_back = in_node.m_set_parameter(IoNodeParamKeys.DEV, former_name)
                        if put_back.m_is_err():
                            stuck.append(in_node.m_get_name())
                    message = self.m_add_warnings(message, self.__m_revert_modes(changed, stuck))
                    return ServiceResult.s_Err(message, data=False)
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(f"Global node settings apply failed: {exc}")
        finally:
            pass

    def __m_revert_modes(
        self, changed: list[tuple[AudioNode, NodeConfigMode]], stuck: list[str]
    ) -> ServiceResult[bool]:
        """Give every node its former mode again; the error names those that refuse that too.

        stuck holds the nodes that already refused to take another former value back.
        """
        try:
            stuck = stuck + [
                node.m_get_name()
                for node, former in changed
                if node.m_get_config_mode() != former
                and not node.m_set_config_mode(former)
                and node.m_get_name() not in stuck
            ]
            if not stuck:
                return ServiceResult.s_Ok(True)
            return ServiceResult.s_Err(
                ControllerConstants.WARN_NODES_NOT_REVERTED.format(", ".join(stuck)), data=False
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                ControllerConstants.WARN_NODES_NOT_REVERTED.format(exc), data=False
            )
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

    def __m_reconfigure_engine(
        self, config: AudioEngineConfig
    ) -> ServiceResult[ServiceResult[bool]]:
        """Reconfigure the engine; the data says how the output sinks followed its buffer size.

        A sink fills to a target made from the buffer size it was opened with: too low for a larger
        buffer it runs dry in every block, too high for a smaller one it only adds delay. A sink
        that cannot reopen reports that in its own status and is retried by the reconnect pass.
        """
        try:
            result = self.__m_engine.m_reconfigure(config)
            if result.m_is_err():
                return result.m_as_error()
            return ServiceResult.s_Ok(self.__m_notify_reconfigured(), result.m_get_message())
        except Exception as exc:
            return ServiceResult.s_Err(f"Engine reconfigure failed: {exc}")
        finally:
            pass

    def __m_revert_engine_config(self, prev_cfg: AudioEngineConfig) -> ServiceResult[bool]:
        """Compensate a reconfigure whose follow-up node apply failed."""
        try:
            reverted = self.__m_reconfigure_engine(prev_cfg)
            outputs = reverted.m_get_data()
            if outputs is not None:
                return outputs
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

    def __m_apply_config(
        self,
        cur: AudioEngineConfig,
        new_cfg: AudioEngineConfig,
        dev_name: str | None,
        target_mode: NodeConfigMode | None,
    ) -> ServiceResult[ServiceResult[bool]]:
        """Reconfigure the engine and set the nodes; the data says how the outputs followed.

        A node that refuses puts the engine back on its former settings.
        """
        try:
            applied = ServiceResult.s_Ok(
                ServiceResult.s_Ok(True), ControllerConstants.MSG_GLOBAL_UPDATED
            )
            reconfigured = new_cfg != cur
            if reconfigured:
                applied = self.__m_reconfigure_engine(new_cfg)
                if applied.m_is_err():
                    return applied

            if dev_name is None and target_mode is None:
                return applied
            node_res = self.__m_executor.m_execute(
                lambda: self.m_apply_global_node_settings(dev_name, target_mode)
            )
            if node_res.m_is_err():
                message = node_res.m_get_message()
                if reconfigured:
                    message = self.m_add_warnings(message, self.__m_revert_engine_config(cur))
                return ServiceResult.s_Err(message, code=node_res.m_get_code())
            return applied
        except Exception:
            raise
        finally:
            pass

    def __m_save_global(self, store_patch: dict[str, object]) -> ServiceResult[bool]:
        """Save the live global settings; Ok when persistence is not bound."""
        try:
            if self.__m_state_store is None:
                return ServiceResult.s_Ok(False)
            changed = self.__m_state_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(document, store_patch),
                SettingsSaving.NOW_OR_NEXT,
            )
            return self.m_check_saved(changed)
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
            with self.__m_write_lock:
                cur = self.__m_engine.m_get_config()
                buffer_res = self.__m_parse_buffer_preset(payload)
                if buffer_res.m_is_err():
                    return buffer_res.m_as_error()
                mode_res = Api_Parse_App_Mode(payload)
                if mode_res.m_is_err():
                    return mode_res.m_as_error()
                raw_monitor = payload.get(ApiResponseKeys.MONITOR_ENABLED, cur.m_monitor_enabled)
                if not isinstance(raw_monitor, bool):
                    return ServiceResult.s_Err(
                        ControllerConstants.MSG_FLAG_NOT_BOOL.format(
                            field=ApiResponseKeys.MONITOR_ENABLED
                        ),
                        code=StatusCode.INVALID_PARAMETER,
                    )
                sent_preset = buffer_res.m_get_data()
                target_mode = mode_res.m_get_data()

                present = Api_Get_Present_Mic(self.__m_pipeline.m_get_graph(), self.__m_state_store)
                device_res = Api_Resolve_Input_Device(self.__m_discovery, cur, payload, present)
                device = device_res.m_get_data()
                if device is None:
                    return device_res.m_as_error()
                buffer_preset = sent_preset or cur.m_buffer_size
                device_changed = device.m_device_index != cur.m_input_device_index
                recommended_buf = device.m_recommended_buffer
                if sent_preset is None and device_changed and recommended_buf is not None:
                    buffer_preset = recommended_buf
                new_cfg = replace(
                    cur,
                    m_input_device_index=device.m_device_index,
                    m_input_sample_rate=device.m_sample_rate,
                    m_buffer_size=buffer_preset,
                    m_monitor_enabled=raw_monitor,
                )

                with self.m_hold_changes(self.__m_state_store):
                    applied = self.__m_apply_config(cur, new_cfg, device.m_name, target_mode)
                    outputs = applied.m_get_data()
                    if applied.m_is_err() or outputs is None:
                        return applied.m_as_error()
                    # the level decides whether the echo canceller works at a strength of 0 %
                    captured = ServiceResult.s_Ok(False)
                    if target_mode is not None:
                        captured = self.__m_speaker_capture.m_sync()

                    store_patch: dict[str, object] = dict(payload)
                    store_patch[SettingsJsonKeys.BUFFER_SIZE] = buffer_preset.value
                    store_patch[SettingsJsonKeys.INPUT_DEVICE_INDEX] = device.m_device_index
                    if device.m_name is not None:
                        store_patch[SettingsJsonKeys.INPUT_DEVICE_NAME] = device.m_name
                    if device.m_host_api is not None:
                        store_patch[SettingsJsonKeys.INPUT_DEVICE_HOST_API] = device.m_host_api
                    saved = self.__m_save_global(store_patch)
                return self.m_answer_live(
                    self.__m_describe_global(), applied.m_get_message(), outputs, captured, saved
                )
        except Exception as exc:
            return ServiceResult.s_Err(f"Global settings update failed: {exc}")
        finally:
            pass
