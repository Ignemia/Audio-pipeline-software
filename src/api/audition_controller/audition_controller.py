"""Click-to-Audition REST controller: which nodes the monitor plays."""

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.audition_controller.utils import Api_Order_Audition_Ids
from src.api.base_api_controller import BaseApiController
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.api.speaker_capture_switch import SpeakerCaptureSwitch
from src.audio import INodeCommandExecutor
from src.common import NodeIdNormalizer
from src.config import (
    ISettingsDocumentStore,
    RuntimeEnvironmentPolicy,
    SettingsDocumentEditor,
    SettingsSaving,
)
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import (
    AudioPipelineService,
    AuditionConstants,
    AuditionMode,
    AuditionSelection,
    GraphConstants,
    INodeGraphView,
)


class AuditionController(BaseApiController):
    """Exposes GET and POST /api/audition with the four audition modes."""

    def __init__(
        self,
        graph: INodeGraphView,
        pipeline: AudioPipelineService,
        env_policy: RuntimeEnvironmentPolicy,
        command_executor: INodeCommandExecutor,
        speaker_capture: SpeakerCaptureSwitch,
        state_store: ISettingsDocumentStore | None = None,
    ) -> None:
        """command_executor runs the changes between two audio blocks; no store saves nothing."""
        try:
            self.__m_graph: INodeGraphView = graph
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_env_policy: RuntimeEnvironmentPolicy = env_policy
            self.__m_executor: INodeCommandExecutor = command_executor
            self.__m_speaker_capture: SpeakerCaptureSwitch = speaker_capture
            self.__m_state_store: ISettingsDocumentStore | None = state_store
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register the audition endpoints."""
        try:
            routes = (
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
            )
            return self.m_register_all(router, routes)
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
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.GRAPH)
        finally:
            pass

    def m_set_audition(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Switch audition selection with a 5 ms crossfade; a preview is played but not saved."""
        try:
            raw_ids = payload.get(ApiResponseKeys.SELECTED_NODE_IDS)
            if raw_ids is None and isinstance(payload.get(ApiResponseKeys.NODE_ID), str):
                raw_ids = [payload[ApiResponseKeys.NODE_ID]]
            if not isinstance(raw_ids, list):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_AUDITION_ARG_REQ,
                    code=StatusCode.INVALID_PARAMETER,
                )

            normalized = [NodeIdNormalizer.s_Normalize(str(node_id)) for node_id in raw_ids]
            env_res = self.__m_env_policy.m_validate_audition_ids(normalized, self.__m_graph)
            if env_res.m_is_err():
                return env_res.m_as_error()
            for node_id in normalized:
                if self.__m_graph.m_get_node(node_id).m_is_err():
                    return ServiceResult.s_Err(
                        GraphConstants.MSG_NODE_NOT_FOUND,
                        code=StatusCode.NOT_FOUND,
                    )

            raw_mode = payload.get(AuditionConstants.KEY_MODE)
            parsed_mode = None
            if raw_mode is not None:
                parsed_mode = AuditionMode.s_TryFromStr(raw_mode)
                if parsed_mode is None:
                    return ServiceResult.s_Err(
                        AuditionConstants.MSG_INVALID_AUDITION_MODE,
                        code=StatusCode.INVALID_PARAMETER,
                    )

            is_preview = payload.get(ApiResponseKeys.PREVIEW, False) is True
            with self.m_hold_changes(self.__m_state_store):
                canonical_ids = Api_Order_Audition_Ids(self.__m_graph, normalized)
                selection = AuditionSelection.s_FromNodeIds(
                    canonical_ids, explicit_mode=parsed_mode
                )
                if parsed_mode is not None and selection.m_mode != parsed_mode:
                    return ServiceResult.s_Err(  # never play something else than was asked for
                        AuditionConstants.MSG_AUDITION_MODE_MISMATCH,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                select_res = self.__m_pipeline.m_switch_audition(
                    selection, self.__m_executor.m_execute
                )
                if select_res.m_is_err():
                    return select_res.m_as_error()
                captured = self.__m_speaker_capture.m_sync()
                saved: ServiceResult[bool] = ServiceResult.s_Ok(False)
                if self.__m_state_store is not None and not is_preview:
                    changed = self.__m_state_store.m_update_document(
                        lambda document: SettingsDocumentEditor.s_SetAudition(document, selection),
                        SettingsSaving.NOW_OR_NEXT,
                    )
                    saved = self.m_check_saved(changed)
            return self.m_answer_live(
                selection.m_to_dict(), ControllerConstants.MSG_AUDITION_UPDATED, captured, saved
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.GRAPH)
        finally:
            pass
