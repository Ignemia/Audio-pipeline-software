"""DAG topology rewiring, node parameter updates, and Click-to-Audition REST controller."""

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.api.graph_controller.utils import (
    Api_Extract_Preset_Patch,
    Api_Order_Audition_Ids,
    Api_Parse_Edge_Payload,
    Api_Parse_Node_Update_Inputs,
    Api_Serialize_Node_State,
)
from src.audio import (
    AudioEngineService,
    INodeCommandExecutor,
    LoopbackTargetResolver,
    WorkerCommandExecutor,
)
from src.common import JsonNumber, NodeIdNormalizer
from src.config import PipelineStateStoreService, RuntimeEnvironmentPolicy, SettingsJsonKeys
from src.diagnostics import RuntimeEventCategory
from src.dsp_core import (
    AudioNode,
    ICalibratable,
    NodeConfigMode,
    NodeIds,
    ServiceResult,
    StatusCode,
)
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionConstants,
    AuditionSelection,
    GraphJsonKeys,
)
from src.dsp_nodes.gate import GateConstants


class GraphController(BaseApiController):
    """Exposes DAG rewiring, node parameter updates, and 4-mode Click-to-Audition endpoints."""

    def __init__(
        self,
        graph: AudioGraphService,
        pipeline: AudioPipelineService,
        state_store: PipelineStateStoreService | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
        engine: AudioEngineService | None = None,
        command_executor: INodeCommandExecutor | None = None,
    ) -> None:
        """Bind graph, pipeline, state store, environment policy, engine, and executor."""
        try:
            self.__m_graph: AudioGraphService = graph
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_state_store: PipelineStateStoreService | None = state_store
            self.__m_env_policy: RuntimeEnvironmentPolicy = (
                env_policy if env_policy is not None else RuntimeEnvironmentPolicy()
            )
            self.__m_engine: AudioEngineService | None = engine
            self.__m_executor: INodeCommandExecutor = self.c_ResolveExecutor(
                command_executor, engine
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_ResolveExecutor(
        command_executor: INodeCommandExecutor | None,
        engine: AudioEngineService | None,
    ) -> INodeCommandExecutor:
        """Prefer an explicit executor, else the engine's worker executor, else run inline."""
        try:
            if command_executor is not None:
                return command_executor
            if engine is not None:
                return engine.m_get_command_executor()
            return WorkerCommandExecutor()
        except Exception:
            return WorkerCommandExecutor()
        finally:
            pass

    @staticmethod
    def s_RestoreNodeSnapshot(
        node: AudioNode,
        enabled: bool,
        mode: NodeConfigMode,
        params: dict[str, object],
    ) -> bool:
        """Restore prior parameter values after a rejected mutation without resetting DSP state."""
        try:
            return node.m_restore_parameter_snapshot(params, enabled=enabled, mode=mode).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register graph topology, audition, and node parameter endpoints."""
        try:
            routes = (
                ApiRoute(
                    HttpMethod.GET,
                    ApiRouteConstants.ROUTE_GRAPH,
                    self.m_get_graph,
                    RuntimeEventCategory.GRAPH,
                ),
                ApiRoute(
                    HttpMethod.POST,
                    ApiRouteConstants.ROUTE_GRAPH_EDGES,
                    self.m_update_edges,
                    RuntimeEventCategory.GRAPH,
                ),
                ApiRoute(
                    HttpMethod.GET,
                    ApiRouteConstants.ROUTE_AUDITION,
                    self.m_get_audition,
                    RuntimeEventCategory.AUDITION,
                ),
                ApiRoute(
                    HttpMethod.POST,
                    ApiRouteConstants.ROUTE_AUDITION,
                    self.m_set_audition,
                    RuntimeEventCategory.AUDITION,
                ),
                ApiRoute(
                    HttpMethod.POST,
                    ApiRouteConstants.ROUTE_GATE_CALIBRATE,
                    self.m_calibrate_gate,
                    RuntimeEventCategory.NODE,
                ),
                ApiRoute(
                    HttpMethod.GET,
                    ApiRouteConstants.ROUTE_NODE,
                    self.m_get_node,
                    RuntimeEventCategory.NODE,
                ),
                ApiRoute(
                    HttpMethod.PUT,
                    ApiRouteConstants.ROUTE_NODE,
                    self.m_update_node,
                    RuntimeEventCategory.NODE,
                ),
            )
            for route in routes:
                router.m_register_route(route)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_graph(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return full DAG topology, compiled execution order, and environment gate metadata."""
        try:
            topology = self.__m_graph.m_to_topology_dict()
            topology[ApiResponseKeys.ENVIRONMENT] = self.__m_env_policy.m_to_dict(
                self.__m_graph
            )
            return ServiceResult.s_Ok(topology, ControllerConstants.MSG_GRAPH_RETRIEVED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed to retrieve graph: {exc}")
        finally:
            pass

    def m_update_edges(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Parse edge list from browser canvas, reject cycles, and compile execution plan."""
        try:
            parse_res = Api_Parse_Edge_Payload(payload.get(GraphJsonKeys.EDGES))
            parsed = parse_res.m_get_data()
            if parse_res.m_is_err() or parsed is None:
                return ServiceResult.s_Err(
                    parse_res.m_get_message(), code=StatusCode.INVALID_PARAMETER
                )

            env_res = self.__m_env_policy.m_validate_edges(parsed, self.__m_graph)
            if env_res.m_is_err():
                return ServiceResult.s_Err(env_res.m_get_message(), code=env_res.m_get_code())

            replace_res = self.__m_executor.m_execute(
                lambda: self.__m_graph.m_replace_edges(parsed)
            )
            plan = replace_res.m_get_data()
            if replace_res.m_is_err() or plan is None:
                return ServiceResult.s_Err(
                    replace_res.m_get_message(), code=replace_res.m_get_code()
                )

            if self.__m_state_store is not None:
                raw_active = payload.get(SettingsJsonKeys.ACTIVE_NODES)
                active_list: list[str] | None = (
                    [str(nid) for nid in raw_active] if isinstance(raw_active, list) else None
                )
                store_res = self.__m_state_store.m_update_graph_topology(
                    parsed, active_nodes=active_list
                )
                if store_res.m_is_err():
                    return ServiceResult.s_Err(
                        store_res.m_get_message(), code=store_res.m_get_code()
                    )

            self.__m_sync_aec_loopback()
            return ServiceResult.s_Ok(plan.m_to_dict(), replace_res.m_get_message())
        except Exception as exc:
            return ServiceResult.s_Err(f"Edge update failed: {exc}")
        finally:
            pass

    def __m_sync_aec_loopback(self) -> bool:
        """Keep AudioEngineService loopback active iff 'aec' needs loopback."""
        try:
            if self.__m_engine is None:
                return False
            res = self.__m_graph.m_get_node(NodeIds.AEC)
            aec_node = res.m_get_data()
            if res.m_is_err() or aec_node is None:
                return False
            plan_ids = self.__m_graph.m_get_active_plan().m_get_ordered_ids()
            sel_ids = self.__m_pipeline.m_get_audition_selection().m_get_selected_ids()
            aec_in_use = (NodeIds.AEC in plan_ids) or (NodeIds.AEC in sel_ids)
            target = LoopbackTargetResolver.s_Resolve(aec_node, aec_in_use)
            self.__m_engine.m_set_loopback_target(target.m_device, target.m_should_run)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_audition(
        self,
        _params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return active audition mode and selected node IDs."""
        try:
            return ServiceResult.s_Ok(
                self.__m_pipeline.m_get_audition_selection().m_to_dict(),
                ControllerConstants.MSG_AUDITION_STATE,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Audition query failed: {exc}")
        finally:
            pass

    def m_set_audition(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Switch audition selection and trigger 5 ms raised-cosine crossfade."""
        try:
            raw_ids = payload.get(ApiResponseKeys.SELECTED_NODE_IDS)
            if raw_ids is None and isinstance(payload.get(ApiResponseKeys.NODE_ID), str):
                raw_ids = [payload[ApiResponseKeys.NODE_ID]]
            if not isinstance(raw_ids, list):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_AUDITION_ARG_REQ,
                    code=StatusCode.INVALID_PARAMETER,
                )

            normalized = [NodeIdNormalizer.s_Normalize(str(nid)) for nid in raw_ids]
            env_res = self.__m_env_policy.m_validate_audition_ids(normalized, self.__m_graph)
            if env_res.m_is_err():
                return ServiceResult.s_Err(env_res.m_get_message(), code=env_res.m_get_code())
            for nid in normalized:
                if self.__m_graph.m_get_node(nid).m_is_err():
                    return ServiceResult.s_Err(
                        f"Node '{nid}' not found in graph",
                        code=StatusCode.INVALID_PARAMETER,
                    )

            raw_mode = payload.get(AuditionConstants.KEY_MODE)
            parsed_mode = None
            if raw_mode is not None:
                parsed_mode = AuditionSelection.s_TryParseMode(raw_mode)
                if parsed_mode is None:
                    return ServiceResult.s_Err(
                        AuditionConstants.MSG_INVALID_AUDITION_MODE,
                        code=StatusCode.INVALID_PARAMETER,
                    )

            canonical_ids = Api_Order_Audition_Ids(self.__m_graph, normalized)
            selection = AuditionSelection.s_FromNodeIds(canonical_ids, explicit_mode=parsed_mode)
            select_res = self.__m_pipeline.m_switch_audition(
                selection, self.__m_executor.m_execute
            )
            if select_res.m_is_err():
                return ServiceResult.s_Err(
                    select_res.m_get_message(), code=select_res.m_get_code()
                )
            self.__m_sync_aec_loopback()
            if self.__m_state_store is not None:
                store_res = self.__m_state_store.m_update_audition_selection(selection)
                if store_res.m_is_err():
                    return ServiceResult.s_Err(
                        store_res.m_get_message(), code=store_res.m_get_code()
                    )
            return ServiceResult.s_Ok(
                selection.m_to_dict(), ControllerConstants.MSG_AUDITION_UPDATED
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Audition update failed: {exc}")
        finally:
            pass

    def m_apply_node_update(
        self,
        node: AudioNode,
        enabled: bool | None,
        mode: NodeConfigMode | None,
        filtered_params: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Snapshot, apply, and on failure roll back one node update (runs on DSP worker)."""
        try:
            prev_enabled = node.m_is_enabled()
            prev_mode = node.m_get_config_mode()
            prev_params = node.m_get_all_parameters()
            batch_res = node.m_apply_parameter_batch(
                filtered_params, enabled=enabled, mode=mode
            )
            if batch_res.m_is_err():
                self.s_RestoreNodeSnapshot(node, prev_enabled, prev_mode, prev_params)
                return ServiceResult.s_Err(
                    batch_res.m_get_message(), code=StatusCode.INVALID_PARAMETER
                )

            node_params_now = node.m_get_all_parameters()
            param_updates: dict[str, object] = {
                key_str: node_params_now.get(key_str, val)
                for key_str, val in filtered_params.items()
            }
            for derived_key in node_params_now:
                if derived_key not in param_updates:
                    param_updates[derived_key] = node_params_now[derived_key]
            return ServiceResult.s_Ok(param_updates)
        except Exception as exc:
            return ServiceResult.s_Err(f"Node update apply failed: {exc}")
        finally:
            pass

    def m_get_node(
        self,
        params: dict[str, str],
        _payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Return single AudioNode parameters, enabled state, readiness, and telemetry."""
        try:
            node_id = NodeIdNormalizer.s_Normalize(params.get(ApiResponseKeys.NODE_ID, ""))
            res = self.__m_graph.m_get_node(node_id)
            node = res.m_get_data()
            if res.m_is_err() or node is None:
                return ServiceResult.s_Err(
                    f"Node '{node_id}' not found", code=StatusCode.INVALID_PARAMETER
                )
            if isinstance(node, ICalibratable):
                cal = node.m_consume_calibration_result()
                if cal is not None and self.__m_state_store is not None:
                    self.__m_state_store.m_update_node_settings(
                        node_id=node_id, params=cal.m_get_params()
                    )
            return ServiceResult.s_Ok(
                Api_Serialize_Node_State(node), ControllerConstants.MSG_NODE_RETRIEVED
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Node query failed: {exc}")
        finally:
            pass

    def m_update_node(
        self,
        params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Validate and update AudioNode state, supporting atomic rollback and preview mode."""
        try:
            node_id = NodeIdNormalizer.s_Normalize(params.get(ApiResponseKeys.NODE_ID, ""))
            env_res = self.__m_env_policy.m_validate_node_id(node_id, self.__m_graph)
            if env_res.m_is_err():
                return ServiceResult.s_Err(env_res.m_get_message(), code=env_res.m_get_code())

            res = self.__m_graph.m_get_node(node_id)
            node = res.m_get_data()
            if res.m_is_err() or node is None:
                return ServiceResult.s_Err(
                    f"Node '{node_id}' not found", code=StatusCode.INVALID_PARAMETER
                )

            inputs_res = Api_Parse_Node_Update_Inputs(payload)
            inputs = inputs_res.m_get_data()
            if inputs_res.m_is_err() or inputs is None:
                return ServiceResult.s_Err(
                    inputs_res.m_get_message(), code=inputs_res.m_get_code()
                )
            next_enabled, parsed_mode, filtered_params, raw_params = inputs

            apply_res = self.__m_executor.m_execute(
                lambda: self.m_apply_node_update(
                    node, next_enabled, parsed_mode, filtered_params
                )
            )
            param_updates = apply_res.m_get_data()
            if apply_res.m_is_err() or param_updates is None:
                return ServiceResult.s_Err(
                    apply_res.m_get_message(), code=apply_res.m_get_code()
                )

            is_preview = payload.get(ApiResponseKeys.PREVIEW, False) is True
            if self.__m_state_store is not None and not is_preview:
                preset_val, clear_preset = Api_Extract_Preset_Patch(payload, raw_params)
                store_res = self.__m_state_store.m_update_node_settings(
                    node_id=node_id,
                    enabled=node.m_is_enabled(),
                    mode=parsed_mode,
                    params=param_updates,
                    active_preset=preset_val,
                    clear_active_preset=clear_preset,
                )
                if store_res.m_is_err():
                    return ServiceResult.s_Err(
                        store_res.m_get_message(), code=store_res.m_get_code()
                    )

            if node_id == NodeIds.AEC:
                self.__m_sync_aec_loopback()

            return self.m_get_node(params, {})
        except Exception as exc:
            return ServiceResult.s_Err(f"Node update failed: {exc}")
        finally:
            pass

    def m_calibrate_gate(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Trigger non-blocking Noise Gate room-floor calibration on the audio thread."""
        try:
            env_res = self.__m_env_policy.m_validate_node_id(NodeIds.GATE, self.__m_graph)
            if env_res.m_is_err():
                return ServiceResult.s_Err(env_res.m_get_message(), code=env_res.m_get_code())

            node_res = self.__m_graph.m_get_node(NodeIds.GATE)
            node = node_res.m_get_data()
            if node_res.m_is_err() or not isinstance(node, ICalibratable):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_GATE_CAL_NOT_FOUND,
                    code=StatusCode.INVALID_PARAMETER,
                )

            duration = JsonNumber.s_Float(
                payload.get(ApiResponseKeys.DURATION_MS, GateConstants.CAL_DEFAULT_MS)
            )
            if duration is None:
                return ServiceResult.s_Err(
                    GateConstants.MSG_INVALID_CAL_DURATION,
                    code=StatusCode.INVALID_PARAMETER,
                )
            calibratable: ICalibratable = node
            start_res = self.__m_executor.m_execute(
                lambda: calibratable.m_start_calibration(duration_ms=duration)
            )
            if start_res.m_is_err():
                return ServiceResult.s_Err(
                    start_res.m_get_message(), code=start_res.m_get_code()
                )

            return ServiceResult.s_Ok(
                {
                    ApiResponseKeys.NODE_ID: NodeIds.GATE,
                    ApiResponseKeys.CALIBRATING: True,
                    ApiResponseKeys.DURATION_MS: duration,
                },
                start_res.m_get_message(),
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Gate calibration failed: {exc}")
        finally:
            pass
