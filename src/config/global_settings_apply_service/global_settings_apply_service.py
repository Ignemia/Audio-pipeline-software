"""Changes the microphone, buffer size, monitor flag and app mode, live and saved."""

from __future__ import annotations

import threading
from collections.abc import Callable

from src.audio import (
    AudioEngineConfig,
    AudioEngineConstants,
    AudioEngineService,
    DeviceDiscoveryService,
    INodeCommandExecutor,
)
from src.config.enums import SettingsSaving
from src.config.global_settings_apply_service.utils import (
    Config_Build_Engine_Config,
    Config_Get_Present_Mic,
    Config_Resolve_Input_Device,
)
from src.config.global_update_outcome import GlobalUpdateOutcome
from src.config.global_update_request import GlobalUpdateRequest
from src.config.i_settings_document_store import ISettingsDocumentStore
from src.config.resolved_input_device import ResolvedInputDevice
from src.config.settings_answer_builder import SettingsAnswerBuilder
from src.config.settings_document_editor import SettingsDocumentEditor
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.state_store_constants import StateStoreConstants
from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import LoggedFailure, RuntimeEventCategory, RuntimeLog
from src.dsp_core import AudioNode, NodeConfigMode, ServiceResult
from src.dsp_graph import AudioPipelineService, GraphConstants
from src.dsp_nodes.io_common import IoNodeParamKeys


class GlobalSettingsApplyService:
    """Makes an update of the global settings live and saves it; a refused one is undone."""

    def __init__(
        self,
        engine: AudioEngineService,
        discovery: DeviceDiscoveryService,
        pipeline: AudioPipelineService,
        state_store: ISettingsDocumentStore,
        sync_speaker_capture: Callable[[], ServiceResult[bool]],
        command_executor: INodeCommandExecutor | None = None,
        on_reconfigured: Callable[[], bool] | None = None,
        *,
        write_lock: threading.RLock,
    ) -> None:
        """Bind the services of a change of the global settings.

        sync_speaker_capture runs after a new app mode. on_reconfigured runs after every engine
        reconfigure of this service, so the output sinks (OutputRoutingService.m_apply_saved)
        follow a new buffer size. write_lock is shared with everything that opens or renumbers
        sound devices, so no start meets a device scan.
        """
        try:
            self.__m_engine: AudioEngineService = engine
            self.__m_discovery: DeviceDiscoveryService = discovery
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_state_store: ISettingsDocumentStore = state_store
            self.__m_sync_speaker_capture: Callable[[], ServiceResult[bool]] = sync_speaker_capture
            self.__m_executor: INodeCommandExecutor = (
                command_executor
                if command_executor is not None
                else engine.m_get_command_executor()
            )
            self.__m_on_reconfigured: Callable[[], bool] | None = on_reconfigured
            self.__m_lock: threading.RLock = write_lock
        except Exception:
            raise
        finally:
            pass

    def __m_add_problem(self, message: str, reverted: ServiceResult[bool]) -> str:
        """Return the message, followed by what could not be put back; logs that too."""
        try:
            if reverted.m_is_ok():
                return message
            problem = reverted.m_get_message()
            RuntimeLog.s_Warning(problem, RuntimeEventCategory.SETTINGS)
            return SettingsAnswerBuilder.s_JoinWarning(message, problem)
        except Exception:
            return message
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
                    message = StateStoreConstants.MSG_MODE_REFUSED.format(node.m_get_name())
                    stuck: list[str] = []
                    if in_node is not None and former_name is not None:
                        put_back = in_node.m_set_parameter(IoNodeParamKeys.DEV, former_name)
                        if put_back.m_is_err():
                            stuck.append(in_node.m_get_name())
                    message = self.__m_add_problem(message, self.__m_revert_modes(changed, stuck))
                    return ServiceResult.s_Err(message, data=False)
            return ServiceResult.s_Ok(True)
        except Exception:
            raise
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
                StateStoreConstants.MSG_NODES_NOT_REVERTED.format(", ".join(stuck)), data=False
            )
        except Exception:
            raise
        finally:
            pass

    def __m_notify_reconfigured(self) -> ServiceResult[bool]:
        """Run the post-reconfigure hook (output sinks) when one is bound."""
        try:
            if self.__m_on_reconfigured is None or self.__m_on_reconfigured():
                return ServiceResult.s_Ok(True)
            return ServiceResult.s_Err(StateStoreConstants.MSG_OUTPUTS_NOT_SET_UP, data=False)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc,
                RuntimeEventCategory.SETTINGS,
                StateStoreConstants.MSG_OUTPUTS_NOT_SET_UP,
                data=False,
            )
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
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.ENGINE, AudioEngineConstants.MSG_RECONFIGURE_FAILED
            )
        finally:
            pass

    def __m_revert_engine_config(self, prev_cfg: AudioEngineConfig) -> ServiceResult[bool]:
        """Compensate a reconfigure whose follow-up node apply failed."""
        try:
            reverted = self.__m_reconfigure_engine(prev_cfg)
            outputs = reverted.m_get_data()
            if outputs is not None:
                return outputs
            message = StateStoreConstants.MSG_ENGINE_NOT_REVERTED.format(reverted.m_get_message())
            return ServiceResult.s_Err(message, data=False)
        except Exception as exc:
            return LoggedFailure.s_Answer(
                StateStoreConstants.MSG_ENGINE_NOT_REVERTED.format(LoggedFailure.MSG_UNEXPECTED),
                exc,
                RuntimeEventCategory.SETTINGS,
                data=False,
            )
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
                ServiceResult.s_Ok(True), StateStoreConstants.MSG_GLOBAL_UPDATED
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
                    message = self.__m_add_problem(message, self.__m_revert_engine_config(cur))
                return ServiceResult.s_Err(message, code=node_res.m_get_code())
            return applied
        except Exception:
            raise
        finally:
            pass

    def __m_save(
        self, request: GlobalUpdateRequest, config: AudioEngineConfig, device: ResolvedInputDevice
    ) -> ServiceResult[UserSettingsDocument]:
        """Save what was sent, with the microphone and the buffer size that are live now."""
        try:
            values: dict[str, object] = dict(request.m_sent)
            values[SettingsJsonKeys.BUFFER_SIZE] = config.m_buffer_size.value
            values[SettingsJsonKeys.INPUT_DEVICE_INDEX] = device.m_device_index
            if device.m_name is not None:
                values[SettingsJsonKeys.INPUT_DEVICE_NAME] = device.m_name
            if device.m_host_api is not None:
                values[SettingsJsonKeys.INPUT_DEVICE_HOST_API] = device.m_host_api
            return self.__m_state_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeGlobal(document, values),
                SettingsSaving.NOW_OR_NEXT,
            )
        except Exception:
            raise
        finally:
            pass

    def m_apply(self, request: GlobalUpdateRequest) -> ServiceResult[GlobalUpdateOutcome]:
        """Find the microphone, make the update live, then save it; an error changes nothing."""
        try:
            with self.__m_lock:
                current = self.__m_engine.m_get_config()
                present = Config_Get_Present_Mic(
                    self.__m_pipeline.m_get_graph(), self.__m_state_store
                )
                found = Config_Resolve_Input_Device(self.__m_discovery, current, request, present)
                device = found.m_get_data()
                if device is None:
                    return found.m_as_error()
                config = Config_Build_Engine_Config(current, request, device)

                with self.__m_state_store.m_hold_changes():
                    applied = self.__m_apply_config(
                        current, config, device.m_name, request.m_app_mode
                    )
                    outputs = applied.m_get_data()
                    if applied.m_is_err() or outputs is None:
                        return applied.m_as_error()
                    # the level decides whether the echo canceller works at a strength of 0 %
                    captured = ServiceResult.s_Ok(False)
                    if request.m_app_mode is not None:
                        captured = self.__m_sync_speaker_capture()
                    saved = self.__m_save(request, config, device)
                return ServiceResult.s_Ok(
                    GlobalUpdateOutcome(applied.m_get_message(), outputs, captured, saved)
                )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_GLOBAL_NOT_APPLIED
            )
        finally:
            pass
