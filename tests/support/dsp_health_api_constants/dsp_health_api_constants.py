"""Constants for GET /api/state degraded DSP health integration tests."""

from src.api import ApiResponseKeys
from src.dsp_core import NodeFaultConstants


class DspHealthApiConstants:
    """Node id, wait timing, and the valid parameter used to re-arm the compressor."""

    NODE_ID: str = "comp"
    HTTP_OK: int = 200
    WAIT_S: float = 5.0
    POLL_S: float = 0.01
    PARAM_RATIO: float = 3.0
    ENGINE_RUNNING: str = "RUNNING"
    BOOM: str = "compressor cannot handle this input"
    KEY_STATUS: str = "engine_status"
    KEY_HEALTH: str = ApiResponseKeys.DSP_HEALTH
    HEALTH_DEGRADED: str = "degraded"
    HEALTH_BYPASSED: str = "bypassed_nodes"
    HEALTH_FAULTED: str = "faulted_nodes"
    FAULT_BYPASSED: str = NodeFaultConstants.KEY_BYPASSED
