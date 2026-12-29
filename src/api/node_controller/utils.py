"""Helpers of NodeController: the JSON answer about a node."""

from src.api.api_response_keys import ApiResponseKeys
from src.config import SettingsJsonKeys
from src.dsp_core import AudioNode, IResponseCurveNode, ResponseCurve
from src.dsp_graph import GraphJsonKeys


def Api_Serialize_Response_Curve(curve: ResponseCurve) -> dict[str, object]:
    """Turn a response curve into the lists and keys of the JSON answer."""
    try:
        return {
            ApiResponseKeys.CURVE_FREQS_HZ: list(curve.m_freqs_hz),
            ApiResponseKeys.CURVE_TARGET_DB: list(curve.m_target_db),
            ApiResponseKeys.CURVE_RESPONSE_DB: list(curve.m_response_db),
            ApiResponseKeys.CURVE_REMOVED: [
                {ApiResponseKeys.CURVE_LOW_HZ: low, ApiResponseKeys.CURVE_HIGH_HZ: high}
                for low, high in curve.m_removed_hz
            ],
        }
    except Exception as exc:
        raise RuntimeError(f"Response curve serialization failed: {exc}") from exc
    finally:
        pass


def Api_Serialize_Node_State(node: AudioNode) -> dict[str, object]:
    """Serialize AudioNode status, mode, parameters, and telemetry dictionary."""
    try:
        state: dict[str, object] = {
            ApiResponseKeys.NODE_ID: node.m_get_node_id(),
            ApiResponseKeys.NAME: node.m_get_name(),
            SettingsJsonKeys.ENABLED: node.m_is_enabled(),
            SettingsJsonKeys.MODE: node.m_get_config_mode().value,
            GraphJsonKeys.IMPLEMENTATION_STATUS: node.m_get_implementation_status().value,
            GraphJsonKeys.IS_IMPLEMENTED: node.m_is_implemented(),
            SettingsJsonKeys.PARAMS: node.m_get_all_parameters(),
            ApiResponseKeys.TELEMETRY: node.m_get_telemetry().m_to_dict(),
        }
        if isinstance(node, IResponseCurveNode):
            curve = node.m_get_response_curve()
            data = curve.m_get_data()
            if curve.m_is_ok() and data is not None:
                state[ApiResponseKeys.RESPONSE] = Api_Serialize_Response_Curve(data)
        return state
    except Exception as exc:
        raise RuntimeError(f"Node state unavailable: {exc}") from exc
    finally:
        pass
