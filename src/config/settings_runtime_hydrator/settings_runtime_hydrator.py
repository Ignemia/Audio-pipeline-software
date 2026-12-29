"""Applies a UserSettingsDocument to the running app, at the start and on every replacement."""

from collections.abc import Callable
from dataclasses import replace

from src.audio import (
    AudioEngineService,
    AudioEngineStatus,
    BufferSizePreset,
    DeviceDiscoveryService,
    INodeCommandExecutor,
    LoopbackTargetResolver,
)
from src.config.default_document_source import DefaultDocumentSource
from src.config.global_settings_model import GlobalSettingsModel
from src.config.node_settings_model import NodeSettingsModel
from src.config.runtime_environment_policy import RuntimeEnvironmentPolicy
from src.config.saved_input_device_resolver import SavedInputDeviceResolver
from src.config.saved_microphone_match import SavedMicrophoneMatch
from src.config.saved_node_settings_applier import SavedNodeSettingsApplier
from src.config.saved_parameter_cleaner import SavedParameterCleaner
from src.config.settings_runtime_hydrator.utils import (
    Config_Take_Live_Node_Params,
    Config_Take_Live_Wiring,
)
from src.config.state_store_constants import StateStoreConstants
from src.config.state_store_json_keys import StateStoreJsonKeys
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import NodeConfigMode, ServiceResult, StatusCode
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionMode,
    AuditionSelection,
    GraphConstants,
)
from src.dsp_nodes.io_common import IoNodeParamKeys


class SettingsRuntimeHydrator:
    """Applies a UserSettingsDocument onto live discovery, graph, pipeline, and engine."""

    def __init__(
        self,
        discovery: DeviceDiscoveryService,
        graph: AudioGraphService,
        pipeline: AudioPipelineService,
        engine: AudioEngineService,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        command_executor: INodeCommandExecutor | None = None,
    ) -> None:
        """Bind the live services; the start, an import, a profile and a reset use it."""
        try:
            self.__m_discovery: DeviceDiscoveryService = discovery
            self.__m_graph: AudioGraphService = graph
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_engine: AudioEngineService = engine
            self.__m_env_policy: RuntimeEnvironmentPolicy | None = env_policy
            self.__m_defaults: DefaultDocumentSource = DefaultDocumentSource(env_policy, graph)
            self.__m_devices: SavedInputDeviceResolver = SavedInputDeviceResolver(discovery)
            self.__m_nodes: SavedNodeSettingsApplier = SavedNodeSettingsApplier(graph)
            self.__m_cleaner: SavedParameterCleaner = SavedParameterCleaner(graph)
            self.__m_executor: INodeCommandExecutor = (
                command_executor
                if command_executor is not None
                else engine.m_get_command_executor()
            )
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsRuntimeHydrator") from exc
        finally:
            pass

    def m_apply_node_settings(
        self,
        doc_nodes: dict[str, NodeSettingsModel],
        app_mode: NodeConfigMode,
        in_given_order: bool = False,
    ) -> ServiceResult[list[str]]:
        """Give every live node the settings of the document (runs on the DSP worker)."""
        try:
            return self.__m_nodes.m_apply(doc_nodes, app_mode, in_given_order)
        except Exception as exc:
            return ServiceResult.s_Err(f"{exc}", code=StatusCode.ERROR, data=[])
        finally:
            pass

    def m_strip_invalid_params(
        self,
        document: UserSettingsDocument,
    ) -> tuple[UserSettingsDocument, int]:
        """Return the document without saved values the live nodes reject, and their count.

        Validation only (side-effect free). Values that fail just on apply, such as a
        missing optional model, are kept so the user's preference survives.
        """
        try:
            return self.__m_cleaner.m_clean(document)
        except Exception:
            return (document, 0)
        finally:
            pass

    def m_take_live_params(
        self, document: UserSettingsDocument, previous: UserSettingsDocument
    ) -> UserSettingsDocument:
        """Return the hydrated document with what the nodes made of the values new in it."""
        try:
            return Config_Take_Live_Node_Params(self.__m_graph, document, previous)
        except Exception:
            return document
        finally:
            pass

    def m_take_live_wiring(self, document: UserSettingsDocument) -> UserSettingsDocument:
        """Return the hydrated document with the wires and the monitored nodes really in use."""
        try:
            wired = Config_Take_Live_Wiring(self.__m_graph, document)
            monitored = self.__m_pipeline.m_get_audition_selection()
            if monitored == wired.m_get_audition():
                return wired
            return wired.m_with_updates(audition=monitored)
        except Exception:
            return document
        finally:
            pass

    def __m_apply_input_device_name(self, device_name: str) -> ServiceResult[bool]:
        """Store the resolved microphone name on the input node (runs on the DSP worker)."""
        try:
            in_node = self.__m_graph.m_get_node(GraphConstants.INPUT_NODE_ID).m_get_data()
            if in_node is None:
                return ServiceResult.s_Ok(False)
            return in_node.m_set_parameter(IoNodeParamKeys.DEV, device_name)
        except Exception as exc:
            return ServiceResult.s_Err(f"{exc}", code=StatusCode.ERROR, data=False)
        finally:
            pass

    def __m_apply_audition_selection(
        self, select: Callable[[], ServiceResult[bool]]
    ) -> ServiceResult[bool]:
        """Switch audition target and reset every shadow clone (runs on the DSP worker)."""
        try:
            select_res = select()
            reset_ok = self.__m_pipeline.m_get_shadow_pool().m_reset_all()
            return ServiceResult.s_Ok(reset_ok) if select_res.m_is_ok() else select_res
        except Exception as exc:
            return ServiceResult.s_Err(f"{exc}", code=StatusCode.ERROR, data=False)
        finally:
            pass

    def m_find_microphone(self, global_cfg: GlobalSettingsModel) -> SavedMicrophoneMatch:
        """Scan the devices when none is known yet, then look for the saved microphone."""
        try:
            if not self.__m_discovery.m_get_cached_devices():
                scan = self.__m_discovery.m_scan_devices()
                if scan.m_is_err():
                    warning = (
                        f"{StateStoreConstants.MSG_DEVICE_SCAN_FAILED}: {scan.m_get_message()}"
                    )
                    rate = global_cfg.m_get_sample_rate()
                    return SavedMicrophoneMatch(None, rate, warning, True)
            is_lost = self.__m_engine.m_get_status() == AudioEngineStatus.INPUT_LOST
            return self.__m_devices.m_resolve(global_cfg, is_input_lost=is_lost)
        except Exception as exc:
            warning = f"{StateStoreConstants.MSG_DEVICE_LOOKUP_FAILED}: {exc}"
            return SavedMicrophoneMatch(None, global_cfg.m_get_sample_rate(), warning, True)
        finally:
            pass

    def __m_apply_wiring(self, document: UserSettingsDocument, warnings: list[str]) -> bool:
        """Replace the wires; a wiring the graph refuses is replaced by that of a new setup."""
        try:
            edge_res = self.__m_executor.m_execute(
                lambda: self.__m_graph.m_replace_edges(document.m_get_edges()),
                timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
            )
            if edge_res.m_get_code() in (StatusCode.INVALID_PARAMETER, StatusCode.NOT_FOUND):
                warnings.append(
                    f"{StateStoreConstants.MSG_SAVED_GRAPH_REJECTED_PREFIX} "
                    f"({edge_res.m_get_message()}); "
                    f"{StateStoreConstants.MSG_SAVED_GRAPH_RESTORED_SUFFIX}"
                )
                fallback_edges = self.__m_defaults.m_create_edges()
                edge_res = self.__m_executor.m_execute(
                    lambda: self.__m_graph.m_replace_edges(fallback_edges),
                    timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
                )
            if edge_res.m_is_err():
                warnings.append(
                    f"{StateStoreConstants.MSG_WIRING_NOT_APPLIED}: {edge_res.m_get_message()}"
                )
            return edge_res.m_is_ok()
        except Exception as exc:
            raise RuntimeError(str(exc)) from exc
        finally:
            pass

    def __m_apply_nodes(
        self, document: UserSettingsDocument, in_given_order: bool, warnings: list[str]
    ) -> bool:
        """Apply the saved settings of every node and name the refused values."""
        try:
            doc_nodes = document.m_get_nodes()
            app_mode = document.m_get_global_settings().m_get_app_mode()
            if not self.__m_nodes.m_prepare(doc_nodes):
                warnings.append(StateStoreConstants.MSG_DETECTOR_NOT_PREPARED)
            nodes_res = self.__m_executor.m_execute(
                lambda: self.m_apply_node_settings(doc_nodes, app_mode, in_given_order),
                timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
            )
            if nodes_res.m_is_err():
                warnings.append(
                    f"{StateStoreConstants.MSG_NODE_PARAMS_NOT_APPLIED}: "
                    f"{nodes_res.m_get_message()}"
                )
            rejected_params = nodes_res.m_get_data() or []
            if rejected_params:
                warnings.append(
                    f"{StateStoreConstants.MSG_SAVED_PARAMS_REJECTED}: "
                    + "; ".join(rejected_params)
                )
            return nodes_res.m_is_ok()
        except Exception as exc:
            raise RuntimeError(str(exc)) from exc
        finally:
            pass

    def __m_select_audition(self, document: UserSettingsDocument) -> AuditionSelection:
        """Return the saved monitored nodes that are on the canvas and usable, else the output."""
        try:
            saved_audition = document.m_get_audition()
            on_canvas = set(document.m_get_active_nodes())
            valid_aud_ids = [
                nid
                for nid in saved_audition.m_selected_ids
                if nid in on_canvas
                and self.__m_graph.m_get_node(nid).m_is_ok()
                and (
                    self.__m_env_policy is None
                    or self.__m_env_policy.m_is_node_id_usable(nid, self.__m_graph)
                )
            ]
            is_lost = bool(saved_audition.m_selected_ids) and not valid_aud_ids
            if saved_audition.m_mode == AuditionMode.MULTI_SUBCHAIN and not is_lost:
                return AuditionSelection.s_FromNodeIds(
                    valid_aud_ids,
                    explicit_mode=AuditionMode.MULTI_SUBCHAIN,
                )
            if valid_aud_ids:
                return AuditionSelection.s_FromNodeIds(valid_aud_ids)
            return AuditionSelection.s_FromNodeIds([GraphConstants.OUTPUT_NODE_ID])
        except Exception as exc:
            raise RuntimeError(str(exc)) from exc
        finally:
            pass

    def __m_apply_audition(self, document: UserSettingsDocument, warnings: list[str]) -> bool:
        """Restore what is monitored; a solo that could not be reset is only a warning."""
        try:
            audition_res = self.__m_pipeline.m_switch_audition(
                self.__m_select_audition(document),
                lambda select: self.__m_executor.m_execute(
                    lambda: self.__m_apply_audition_selection(select),
                    timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
                ),
            )
            if audition_res.m_is_err():
                warnings.append(
                    f"{StateStoreConstants.MSG_AUDITION_NOT_APPLIED}: "
                    f"{audition_res.m_get_message()}"
                )
                return False
            if audition_res.m_get_data() is False:
                warnings.append(StateStoreConstants.MSG_SOLO_NOT_RESET)
            return True
        except Exception as exc:
            raise RuntimeError(str(exc)) from exc
        finally:
            pass

    def __m_apply_microphone(
        self,
        global_cfg: GlobalSettingsModel,
        microphone: SavedMicrophoneMatch,
        warnings: list[str],
    ) -> tuple[BufferSizePreset, bool]:
        """Name the found microphone on the input node.

        Return the buffer size to run with, and whether the name was stored.
        """
        try:
            effective_buffer = global_cfg.m_get_buffer_size()
            if microphone.m_index is None:
                return effective_buffer, True
            found = self.__m_discovery.m_find_device_by_index(microphone.m_index).m_get_data()
            if found is None:
                return effective_buffer, True
            # Only while no microphone was ever chosen: the saved size is then the factory
            # value, not a choice of the user, and the device knows better.
            if (
                not global_cfg.m_get_input_device_name()
                and global_cfg.m_get_input_device_index() is None
            ):
                rec_buf = found.m_get_recommended_buffer_size(global_cfg.m_get_sample_rate())
                if rec_buf is not None:
                    effective_buffer = rec_buf
            dev_name = found.m_name
            dev_res = self.__m_executor.m_execute(
                lambda: self.__m_apply_input_device_name(dev_name),
                timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
            )
            if dev_res.m_is_err():
                warnings.append(
                    f"{StateStoreConstants.MSG_NODE_PARAMS_NOT_APPLIED}: "
                    f"{dev_res.m_get_message()}"
                )
            return effective_buffer, dev_res.m_is_ok()
        except Exception as exc:
            raise RuntimeError(str(exc)) from exc
        finally:
            pass

    def __m_apply_engine(
        self,
        global_cfg: GlobalSettingsModel,
        microphone: SavedMicrophoneMatch,
        buffer_size: BufferSizePreset,
        preserve_monitor: bool,
        warnings: list[str],
    ) -> bool:
        """Restart the engine when the saved settings ask for another one."""
        try:
            cur_engine_cfg = self.__m_engine.m_get_config()
            # A start or a reset must not play the voice by surprise; a replaced or imported
            # document keeps the monitor as it is.
            target_monitor = cur_engine_cfg.m_monitor_enabled if preserve_monitor else False
            engine_cfg = replace(
                cur_engine_cfg,
                m_input_device_index=microphone.m_index,
                m_sample_rate=global_cfg.m_get_sample_rate(),
                m_input_sample_rate=microphone.m_sample_rate,
                m_buffer_size=buffer_size,
                m_monitor_target=global_cfg.m_get_output_routing().m_get_monitor_output_target(),
                m_monitor_enabled=target_monitor,
            )
            if engine_cfg == cur_engine_cfg:
                return True
            reconf_res = self.__m_engine.m_reconfigure_saved(engine_cfg)
            if reconf_res.m_is_err():
                warnings.append(
                    f"{StateStoreConstants.MSG_ENGINE_RECONF_WARN_PREFIX}: "
                    f"{reconf_res.m_get_message()}"
                )
            return reconf_res.m_is_ok()
        except Exception as exc:
            raise RuntimeError(str(exc)) from exc
        finally:
            pass

    def __m_arm_echo_reference(self, warnings: list[str]) -> bool:
        """Let the echo canceller capture the speakers when the wiring asks for it."""
        try:
            target = LoopbackTargetResolver.s_ResolveForEcho(self.__m_pipeline)
            armed = self.__m_engine.m_set_loopback_target(target)
            if target.m_should_run and armed.m_is_err():
                warnings.append(
                    f"{StateStoreConstants.MSG_SPEAKER_CAPTURE}: {armed.m_get_message()}"
                )
                return False
            return True
        except Exception as exc:
            raise RuntimeError(str(exc)) from exc
        finally:
            pass

    def m_hydrate_runtime(
        self,
        document: UserSettingsDocument,
        preserve_monitor: bool = False,
        in_given_order: bool = False,
    ) -> ServiceResult[dict[str, object]]:
        """Apply graph edges, node params/modes/bypass, audition, and engine config safely.

        Monitoring is switched off, unless preserve_monitor keeps it as the engine has it.
        in_given_order is for a document that was merged or sent by a client: there a preset
        replaces the values of its node that stand before it. In a saved one it replaces none.
        """
        try:
            warnings: list[str] = []
            wired = self.__m_apply_wiring(document, warnings)
            nodes_set = self.__m_apply_nodes(document, in_given_order, warnings)
            heard = self.__m_apply_audition(document, warnings)

            global_cfg = document.m_get_global_settings()
            microphone = self.m_find_microphone(global_cfg)
            if microphone.m_warning is not None:
                warnings.append(microphone.m_warning)
            buffer_size, named = self.__m_apply_microphone(global_cfg, microphone, warnings)
            engine_applied = self.__m_apply_engine(
                global_cfg, microphone, buffer_size, preserve_monitor, warnings
            )
            self.__m_arm_echo_reference(warnings)

            nodes_applied = wired and nodes_set and heard and named
            hydration: dict[str, object] = {
                StateStoreJsonKeys.RESOLVED_INPUT_INDEX: microphone.m_index,
                StateStoreJsonKeys.INPUT_SAMPLE_RATE: microphone.m_sample_rate,
                StateStoreJsonKeys.RESOLVED_BUFFER_SIZE: buffer_size.value,
                StateStoreJsonKeys.NODES_APPLIED: nodes_applied,
                StateStoreJsonKeys.ENGINE_APPLIED: engine_applied,
                StateStoreJsonKeys.WARNINGS: warnings,
            }
            if not nodes_applied:
                return ServiceResult.s_Err(
                    StateStoreConstants.MSG_RUNTIME_NOT_APPLIED,
                    code=StatusCode.ERROR,
                    data=hydration,
                )
            return ServiceResult.s_Ok(hydration, StateStoreConstants.MSG_RUNTIME_HYDRATED)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StateStoreConstants.MSG_RUNTIME_NOT_APPLIED}: {exc}",
                code=StatusCode.ERROR,
            )
        finally:
            pass
