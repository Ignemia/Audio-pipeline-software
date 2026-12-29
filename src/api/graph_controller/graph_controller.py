"""DAG topology REST controller: the wires between the nodes."""

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.api.environment_report import EnvironmentReport
from src.api.graph_controller.utils import Api_Parse_Edge_Payload
from src.api.graph_topology_serializer import GraphTopologySerializer
from src.api.speaker_capture_switch import SpeakerCaptureSwitch
from src.audio import INodeCommandExecutor
from src.config import (
    ISettingsDocumentStore,
    RuntimeEnvironmentPolicy,
    SettingsDocumentEditor,
    SettingsJsonKeys,
    SettingsSaving,
)
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService, GraphJsonKeys


class GraphController(BaseApiController):
    """Exposes GET /api/graph and POST /api/graph/edges."""

    def __init__(
        self,
        graph: AudioGraphService,
        env_policy: RuntimeEnvironmentPolicy,
        command_executor: INodeCommandExecutor,
        speaker_capture: SpeakerCaptureSwitch,
        state_store: ISettingsDocumentStore | None = None,
    ) -> None:
        """command_executor runs the changes between two audio blocks; no store saves nothing."""
        try:
            self.__m_graph: AudioGraphService = graph
            self.__m_env_policy: RuntimeEnvironmentPolicy = env_policy
            self.__m_executor: INodeCommandExecutor = command_executor
            self.__m_speaker_capture: SpeakerCaptureSwitch = speaker_capture
            self.__m_state_store: ISettingsDocumentStore | None = state_store
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register the topology endpoints."""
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
            )
            return self.m_register_all(router, routes)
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
            topology = GraphTopologySerializer.s_ToDict(self.__m_graph)
            topology[ApiResponseKeys.ENVIRONMENT] = EnvironmentReport.s_Describe(
                self.__m_env_policy, self.__m_graph
            )
            return ServiceResult.s_Ok(topology, ControllerConstants.MSG_GRAPH_RETRIEVED)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.GRAPH)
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
                return env_res.m_as_error()

            with self.m_hold_changes(self.__m_state_store):
                replace_res = self.__m_executor.m_execute(
                    lambda: self.__m_graph.m_replace_edges(parsed)
                )
                plan = replace_res.m_get_data()
                if replace_res.m_is_err() or plan is None:
                    return replace_res.m_as_error()

                # Before saving: a change that is not saved stays live.
                captured = self.__m_speaker_capture.m_sync()
                saved: ServiceResult[bool] = ServiceResult.s_Ok(False)
                if self.__m_state_store is not None:
                    raw_active = payload.get(SettingsJsonKeys.ACTIVE_NODES)
                    active_list: list[str] | None = (
                        [str(node_id) for node_id in raw_active]
                        if isinstance(raw_active, list)
                        else None
                    )
                    changed = self.__m_state_store.m_update_document(
                        lambda document: SettingsDocumentEditor.s_SetWiring(
                            document, parsed, active_nodes=active_list
                        ),
                        SettingsSaving.NOW_OR_NEXT,
                    )
                    saved = self.m_check_saved(changed)
            return self.m_answer_live(
                plan.m_to_dict(), replace_res.m_get_message(), captured, saved
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.GRAPH)
        finally:
            pass
