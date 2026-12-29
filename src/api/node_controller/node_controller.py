"""Node parameter and noise gate calibration REST controller."""

from src.api.api_response_keys import ApiResponseKeys
from src.api.api_route import ApiRoute
from src.api.api_route_constants import ApiRouteConstants
from src.api.api_router import ApiRouter
from src.api.base_api_controller import BaseApiController
from src.api.calibration_saver import CalibrationSaver
from src.api.controller_constants import ControllerConstants
from src.api.enums import HttpMethod
from src.api.node_controller.utils import Api_Serialize_Node_State
from src.api.node_update_request import NodeUpdateRequest
from src.api.speaker_capture_switch import SpeakerCaptureSwitch
from src.audio import INodeCommandExecutor
from src.common import JsonNumber, NodeIdNormalizer
from src.config import (
    ISettingsDocumentStore,
    RuntimeEnvironmentPolicy,
    SettingsDocumentEditor,
    SettingsSaving,
    StateStoreConstants,
)
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import (
    AudioNode,
    DspLog,
    ICalibratable,
    IPreparedDesignNode,
    IVoiceModelHost,
    NodeIds,
    ServiceResult,
    StatusCode,
)
from src.dsp_graph import GraphConstants, INodeGraphView


class NodeController(BaseApiController):
    """Exposes GET and PUT /api/nodes/<id> and the room calibration of the noise gate."""

    def __init__(
        self,
        graph: INodeGraphView,
        env_policy: RuntimeEnvironmentPolicy,
        command_executor: INodeCommandExecutor,
        speaker_capture: SpeakerCaptureSwitch,
        state_store: ISettingsDocumentStore | None = None,
    ) -> None:
        """command_executor runs the changes between two audio blocks; no store saves nothing."""
        try:
            self.__m_graph: INodeGraphView = graph
            self.__m_env_policy: RuntimeEnvironmentPolicy = env_policy
            self.__m_executor: INodeCommandExecutor = command_executor
            self.__m_speaker_capture: SpeakerCaptureSwitch = speaker_capture
            self.__m_state_store: ISettingsDocumentStore | None = state_store
            self.__m_calibration_saver: CalibrationSaver | None = (
                CalibrationSaver(state_store) if state_store is not None else None
            )
        except Exception:
            raise
        finally:
            pass

    def m_register_routes(self, router: ApiRouter) -> bool:
        """Register the calibration and node endpoints."""
        try:
            routes = (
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
            return self.m_register_all(router, routes)
        except Exception:
            return False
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
                    GraphConstants.MSG_NODE_NOT_FOUND, code=StatusCode.NOT_FOUND
                )
            return ServiceResult.s_Ok(
                Api_Serialize_Node_State(node), ControllerConstants.MSG_NODE_RETRIEVED
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.NODE)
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
                return env_res.m_as_error()

            res = self.__m_graph.m_get_node(node_id)
            node = res.m_get_data()
            if res.m_is_err() or node is None:
                return ServiceResult.s_Err(
                    GraphConstants.MSG_NODE_NOT_FOUND, code=StatusCode.NOT_FOUND
                )

            request_res = NodeUpdateRequest.s_Parse(payload)
            request = request_res.m_get_data()
            if request_res.m_is_err() or request is None:
                return request_res.m_as_error()

            with self.m_hold_changes(self.__m_state_store):
                if isinstance(node, IVoiceModelHost):  # loading a model would stop the sound
                    node.m_prepare_vad_change(request.m_params)
                if isinstance(node, IPreparedDesignNode):  # a filter design takes too long there
                    node.m_prepare_design(request.m_params)
                apply_res = self.__m_executor.m_execute(
                    lambda: self.m_apply_node_update(node, request)
                )
                param_updates = apply_res.m_get_data()
                if apply_res.m_is_err() or param_updates is None:
                    return apply_res.m_as_error()

                captured: ServiceResult[bool] = ServiceResult.s_Ok(False)
                if node_id == NodeIds.AEC:  # before saving: a change that is not saved stays live
                    captured = self.__m_speaker_capture.m_sync()

                saved: ServiceResult[bool] = ServiceResult.s_Ok(False)
                is_preview = payload.get(ApiResponseKeys.PREVIEW, False) is True
                if self.__m_state_store is not None and not is_preview:
                    changed = self.__m_state_store.m_update_document(
                        lambda document: SettingsDocumentEditor.s_ChangeNode(
                            document,
                            node_id=node_id,
                            enabled=node.m_is_enabled(),
                            mode=request.m_mode,
                            params=param_updates,
                            active_preset=request.m_active_preset,
                            clear_active_preset=request.m_clear_active_preset,
                        ),
                        SettingsSaving.NOW_OR_NEXT,
                    )
                    saved = self.m_check_saved(changed)

            answer = self.m_get_node(params, {})
            data = answer.m_get_data()
            if data is None:
                return answer
            return self.m_answer_live(data, answer.m_get_message(), captured, saved)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.NODE)
        finally:
            pass

    def m_apply_node_update(
        self, node: AudioNode, request: NodeUpdateRequest
    ) -> ServiceResult[dict[str, object]]:
        """Apply one node update; the node takes a refused one back (runs on DSP worker)."""
        try:
            batch_res = node.m_apply_parameter_batch(
                request.m_params, enabled=request.m_enabled, mode=request.m_mode
            )
            if batch_res.m_is_err():
                message = batch_res.m_get_message()
                if batch_res.m_get_code() is not StatusCode.INVALID_PARAMETER:  # an inner failure
                    plain = StateStoreConstants.MSG_NODE_FAILED
                    DspLog.s_Error(plain, node.m_get_node_id(), reason=message)
                    message = plain
                return ServiceResult.s_Err(message, code=StatusCode.INVALID_PARAMETER)
            return ServiceResult.s_Ok({**request.m_params, **node.m_get_all_parameters()})
        except Exception:
            raise  # the waiting request answers and logs it
        finally:
            pass

    def __m_find_calibration_obstacle(self) -> str | None:
        """Say why the gate hears nothing at the moment, None when it does."""
        try:
            if not self.__m_executor.m_is_attached():
                return ControllerConstants.MSG_CAL_ENGINE_STOPPED
            if NodeIds.GATE not in self.__m_graph.m_get_active_plan().m_ordered_ids:
                return ControllerConstants.MSG_CAL_GATE_UNWIRED
            return None
        except Exception as exc:
            raise RuntimeError(f"Gate wiring unavailable: {exc}") from exc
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
                return env_res.m_as_error()

            node_res = self.__m_graph.m_get_node(NodeIds.GATE)
            node = node_res.m_get_data()
            if node_res.m_is_err() or not isinstance(node, ICalibratable):
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_GATE_CAL_NOT_FOUND,
                    code=StatusCode.NOT_FOUND,
                )

            calibratable: ICalibratable = node
            duration = JsonNumber.s_Float(
                payload.get(
                    ApiResponseKeys.DURATION_MS, calibratable.m_get_default_calibration_ms()
                )
            )
            if duration is None:
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_CAL_DURATION_NOT_NUMBER,
                    code=StatusCode.INVALID_PARAMETER,
                )
            obstacle = self.__m_find_calibration_obstacle()
            if obstacle is not None:
                return ServiceResult.s_Err(obstacle, code=StatusCode.CONFLICT)
            start_res = self.__m_executor.m_execute(
                lambda: calibratable.m_start_calibration(duration_ms=duration)
            )
            if start_res.m_is_err():
                return start_res.m_as_error()
            if self.__m_calibration_saver is not None:
                watched = self.__m_calibration_saver.m_watch(NodeIds.GATE, calibratable)
                if watched.m_is_err():
                    return watched.m_as_error()

            return ServiceResult.s_Ok(
                {
                    ApiResponseKeys.NODE_ID: NodeIds.GATE,
                    ApiResponseKeys.CALIBRATING: True,
                    ApiResponseKeys.DURATION_MS: duration,
                },
                start_res.m_get_message(),
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.NODE)
        finally:
            pass
