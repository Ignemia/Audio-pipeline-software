"""Applies a UserSettingsDocument onto live discovery, graph, pipeline, and engine services."""

from collections.abc import Callable

from src.audio import (
    AudioEngineService,
    DeviceDiscoveryService,
    INodeCommandExecutor,
    LoopbackTargetResolver,
)
from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.node_settings_model import NodeSettingsModel
from src.config.runtime_environment_policy import RuntimeEnvironmentPolicy
from src.config.settings_runtime_hydrator.utils import (
    Config_Resolve_Saved_Input_Device,
    Config_Split_Saved_Params,
    Config_Strip_Invalid_Node_Params,
    Config_Take_Live_Node_Params,
    Config_Take_Live_Wiring,
)
from src.config.state_store_constants import StateStoreConstants
from src.config.state_store_json_keys import StateStoreJsonKeys
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import AudioNode, NodeConfigMode, ServiceResult, StatusCode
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
        """Initialize startup runtime hydrator."""
        try:
            self.__m_discovery: DeviceDiscoveryService = discovery
            self.__m_graph: AudioGraphService = graph
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_engine: AudioEngineService = engine
            self.__m_env_policy: RuntimeEnvironmentPolicy | None = env_policy
            self.m_executor: INodeCommandExecutor = (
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
    ) -> ServiceResult[list[str]]:
        """Reset and re-apply every live node from the document (runs on the DSP worker).

        Returns the rejected "<node>.<key>: <reason>" entries. A bad value or a failing
        node never discards the rest of that node's, or any other node's, saved config.
        """
        try:
            rejected: list[str] = []
            failed = False
            for live_node in self.__m_graph.m_get_all_nodes():
                nid = live_node.m_get_node_id()
                try:
                    node_cfg = doc_nodes.get(nid)
                    cleared = live_node.m_clear_parameters()
                    was_reset = live_node.m_reset()
                    if not cleared or not was_reset:
                        rejected.append(f"{nid}: {StateStoreConstants.MSG_NODE_NOT_RESET}")
                    if node_cfg is None:
                        switched = live_node.m_set_enabled(True)
                        mode_set = live_node.m_set_config_mode(app_mode)
                        if not switched or not mode_set:
                            rejected.append(f"{nid}: {StateStoreConstants.MSG_NODE_NOT_SWITCHED}")
                        continue
                    rejected.extend(self.__m_apply_saved_node(live_node, node_cfg))
                except Exception as exc:
                    failed = True
                    rejected.append(f"{nid}: {exc}")
            if failed:
                return ServiceResult.s_Err(
                    StateStoreConstants.MSG_NODE_PARAMS_NOT_APPLIED,
                    code=StatusCode.ERROR,
                    data=rejected,
                )
            return ServiceResult.s_Ok(rejected)
        except Exception as exc:
            return ServiceResult.s_Err(f"{exc}", code=StatusCode.ERROR, data=[])
        finally:
            pass

    def __m_apply_saved_node(self, live_node: AudioNode, node_cfg: NodeSettingsModel) -> list[str]:
        """Apply one saved node: valid keys as one batch, single keys only if that fails too.

        The batch keeps rules that link keys (gate thresholds, AEC Basic strength, KD-028).
        """
        try:
            params = dict(node_cfg.m_get_params())
            enabled = node_cfg.m_is_enabled()
            mode = node_cfg.m_get_mode()
            if live_node.m_apply_saved_batch(params, enabled=enabled, mode=mode).m_is_ok():
                return []
            nid = live_node.m_get_node_id()
            valid, rejected = Config_Split_Saved_Params(live_node, params)
            if rejected and (
                live_node.m_apply_saved_batch(valid, enabled=enabled, mode=mode).m_is_ok()
            ):
                return rejected
            switched = live_node.m_set_enabled(enabled)
            mode_set = live_node.m_set_config_mode(mode)
            if not switched or not mode_set:
                rejected.append(f"{nid}: {StateStoreConstants.MSG_NODE_NOT_SWITCHED}")
            for key, value in valid.items():
                res = live_node.m_set_parameter(key, value)
                if res.m_is_err():
                    live_node.m_restore_parameter(key, value)  # may keep it with a fallback
                    rejected.append(f"{nid}.{key}: {res.m_get_message()}")
            return rejected
        except Exception as exc:
            raise RuntimeError(f"Failed applying saved node settings: {exc}") from exc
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
            return Config_Strip_Invalid_Node_Params(self.__m_graph, document)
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

    def m_hydrate_runtime(
        self,
        document: UserSettingsDocument,
        preserve_monitor: bool = False,
    ) -> ServiceResult[dict[str, object]]:
        """Apply graph edges, node params/modes/bypass, audition, and engine config safely."""
        try:
            warnings: list[str] = []

            edge_res = self.m_executor.m_execute(
                lambda: self.__m_graph.m_replace_edges(document.m_get_edges()),
                timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
            )
            if edge_res.m_get_code() in (StatusCode.INVALID_PARAMETER, StatusCode.NOT_FOUND):
                warnings.append(
                    f"{StateStoreConstants.MSG_SAVED_GRAPH_REJECTED_PREFIX} "
                    f"({edge_res.m_get_message()}); "
                    f"{StateStoreConstants.MSG_SAVED_GRAPH_RESTORED_SUFFIX}"
                )
                if (
                    self.__m_env_policy is not None
                    and self.__m_env_policy.m_is_implemented_only()
                ):
                    usable_ids = tuple(
                        n.m_get_node_id()
                        for n in self.__m_graph.m_get_all_nodes()
                        if self.__m_env_policy.m_is_node_usable(n)
                    )
                    fallback_edges = self.__m_env_policy.m_build_default_edges(
                        usable_ids,
                        GraphConstants.INPUT_NODE_ID,
                        GraphConstants.OUTPUT_NODE_ID,
                    )
                else:
                    fallback_edges = DefaultSettingsFactory.s_CreateDefaultEdges()
                edge_res = self.m_executor.m_execute(
                    lambda: self.__m_graph.m_replace_edges(fallback_edges),
                    timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
                )
            if edge_res.m_is_err():
                warnings.append(
                    f"{StateStoreConstants.MSG_WIRING_NOT_APPLIED}: {edge_res.m_get_message()}"
                )

            doc_nodes = document.m_get_nodes()
            app_mode = document.m_get_global_settings().m_get_app_mode()
            nodes_res = self.m_executor.m_execute(
                lambda: self.m_apply_node_settings(doc_nodes, app_mode),
                timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
            )
            nodes_applied = nodes_res.m_is_ok() and edge_res.m_is_ok()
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

            saved_audition = document.m_get_audition()
            on_canvas = set(document.m_get_active_nodes())
            valid_aud_ids = [
                nid
                for nid in saved_audition.m_get_selected_ids()
                if nid in on_canvas
                and self.__m_graph.m_get_node(nid).m_is_ok()
                and (
                    self.__m_env_policy is None
                    or self.__m_env_policy.m_is_node_id_usable(nid, self.__m_graph)
                )
            ]
            is_lost = bool(saved_audition.m_get_selected_ids()) and not valid_aud_ids
            if saved_audition.m_get_mode() == AuditionMode.MULTI_SUBCHAIN and not is_lost:
                selection = AuditionSelection.s_FromNodeIds(
                    valid_aud_ids,
                    explicit_mode=AuditionMode.MULTI_SUBCHAIN,
                )
            elif valid_aud_ids:
                selection = AuditionSelection.s_FromNodeIds(valid_aud_ids)
            else:
                selection = AuditionSelection.s_FromNodeIds([GraphConstants.OUTPUT_NODE_ID])
            audition_res = self.__m_pipeline.m_switch_audition(
                selection,
                lambda select: self.m_executor.m_execute(
                    lambda: self.__m_apply_audition_selection(select),
                    timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
                ),
            )
            if audition_res.m_is_err():
                nodes_applied = False
                warnings.append(
                    f"{StateStoreConstants.MSG_AUDITION_NOT_APPLIED}: "
                    f"{audition_res.m_get_message()}"
                )
            elif audition_res.m_get_data() is False:
                warnings.append(StateStoreConstants.MSG_SOLO_NOT_RESET)

            global_cfg = document.m_get_global_settings()
            dev_idx, in_rate, dev_warning = Config_Resolve_Saved_Input_Device(
                self.__m_discovery, global_cfg
            )
            if dev_warning is not None:
                warnings.append(dev_warning)

            effective_buffer = global_cfg.m_get_buffer_size()
            if dev_idx is not None:
                resolved_dev = self.__m_discovery.m_find_device_by_index(dev_idx).m_get_data()
                if resolved_dev is not None:
                    if (
                        not global_cfg.m_get_input_device_name()
                        and global_cfg.m_get_input_device_index() is None
                    ):
                        rec_buf = resolved_dev.m_get_recommended_buffer_size(
                            global_cfg.m_get_sample_rate()
                        )
                        if rec_buf is not None:
                            effective_buffer = rec_buf
                    dev_name = resolved_dev.m_get_name()
                    dev_res = self.m_executor.m_execute(
                        lambda: self.__m_apply_input_device_name(dev_name),
                        timeout_s=StateStoreConstants.NODE_APPLY_TIMEOUT_S,
                    )
                    if dev_res.m_is_err():
                        nodes_applied = False
                        warnings.append(
                            f"{StateStoreConstants.MSG_NODE_PARAMS_NOT_APPLIED}: "
                            f"{dev_res.m_get_message()}"
                        )

            cur_engine_cfg = self.__m_engine.m_get_config()
            target_monitor = cur_engine_cfg.m_is_monitor_enabled() if preserve_monitor else False
            engine_cfg = cur_engine_cfg.m_with(
                input_device_index=dev_idx,
                sample_rate=global_cfg.m_get_sample_rate(),
                input_sample_rate=in_rate,
                buffer_size=effective_buffer,
                monitor_target=global_cfg.m_get_output_routing().m_get_monitor_output_target(),
                monitor_enabled=target_monitor,
            )
            engine_applied = True
            if not engine_cfg.m_equals_engine_settings(cur_engine_cfg):
                reconf_res = self.__m_engine.m_reconfigure(engine_cfg, is_saved=True)
                engine_applied = reconf_res.m_is_ok()
                if reconf_res.m_is_err():
                    warnings.append(
                        f"{StateStoreConstants.MSG_ENGINE_RECONF_WARN_PREFIX}: "
                        f"{reconf_res.m_get_message()}"
                    )

            target = LoopbackTargetResolver.s_ResolveForEcho(self.__m_pipeline)
            armed = self.__m_engine.m_arm_loopback_target(target.m_device, target.m_should_run)
            if target.m_should_run and armed.m_is_err():
                warnings.append(
                    f"{StateStoreConstants.MSG_SPEAKER_CAPTURE}: {armed.m_get_message()}"
                )

            hydration: dict[str, object] = {
                StateStoreJsonKeys.RESOLVED_INPUT_INDEX: dev_idx,
                StateStoreJsonKeys.INPUT_SAMPLE_RATE: in_rate,
                StateStoreJsonKeys.RESOLVED_BUFFER_SIZE: effective_buffer.value,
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
