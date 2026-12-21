"""Paths, payload keys, and expected values shared by M12 dynamics API tests."""

from src.dsp_core import NodeIds
from src.dsp_nodes.compressor import (
    CompressorDetectMode,
    CompressorParamKeys,
    CompressorTelemetryKeys,
)
from src.dsp_nodes.limiter import LimiterTelemetryKeys


class CompLimiterApiConstants:
    """Paths, payload keys, and expected values shared by the M12 API tests."""

    HTTP_OK: int = 200
    HTTP_BAD_REQUEST: int = 400
    DATA: str = "data"
    ORDERED_IDS: str = "ordered_ids"
    NODE_METRICS: str = "node_metrics"
    CUSTOM_METRICS: str = "custom_metrics"
    SAVE_COUNT: str = "save_count"
    GRAPH_PATH: str = "/api/graph"
    STATE_PATH: str = "/api/state"
    SETTINGS_SAVE_PATH: str = "/api/settings/save"
    TELEMETRY_PATH: str = "/api/telemetry/snapshot"
    COMP_PATH: str = f"/api/nodes/{NodeIds.COMP}"
    LIMITER_PATH: str = f"/api/nodes/{NodeIds.LIMITER}"
    V4_CHAIN: tuple[str, ...] = (
        NodeIds.INPUT,
        NodeIds.GATE,
        NodeIds.AEC,
        NodeIds.HPF,
        NodeIds.SPEECH_GATE,
        NodeIds.EQ,
        NodeIds.LIMITER,
        NodeIds.COMP,
        NodeIds.OUTPUT,
    )
    IMPLEMENTED_NODES: tuple[str, ...] = (
        NodeIds.INPUT,
        NodeIds.GATE,
        NodeIds.AEC,
        NodeIds.HPF,
        NodeIds.SPEECH_GATE,
        NodeIds.DENOISE,
        NodeIds.EQ,
        NodeIds.LIMITER,
        NodeIds.COMP,
        NodeIds.OUTPUT,
        NodeIds.FORMANT_VAD,
    )
    OUT_OF_RANGE_STEP: float = 1.0
    INVALID_MODE: str = "turbo"
    INVALID_DETECT_MODE: str = "InvalidMode"
    INVALID_BOOL: str = "yes"
    NAN_CEILING_BODY: str = '{"params": {"ceiling": NaN}}'
    NAN_THRESH_BODY: str = '{"params": {"thresh": NaN}}'
    COMP_ADVANCED_UPDATE: dict[str, object] = {
        CompressorParamKeys.THRESH: -26.0,
        CompressorParamKeys.RATIO: 5.0,
        CompressorParamKeys.KNEE: 9.0,
        CompressorParamKeys.ATTACK: 6.0,
        CompressorParamKeys.RELEASE: 160.0,
        CompressorParamKeys.LOOKAHEAD: 2.0,
        CompressorParamKeys.MAKEUP: 5.0,
        CompressorParamKeys.DETECT_MODE: CompressorDetectMode.PEAK.value,
        CompressorParamKeys.RMS_WINDOW_MS: 20.0,
        CompressorParamKeys.SIDECHAIN_HPF_HZ: 90.0,
        CompressorParamKeys.AUTO_RELEASE: False,
    }
    COMP_ROLLBACK_THRESH_DB: float = -18.0
    COMP_LIVE_THRESH_DB: float = -30.0
    LIMITER_EXPLICIT_RELEASE_MS: float = 120.0
    SETTLE_S: float = 0.2
    TELEMETRY_KEYS: tuple[str, ...] = (
        CompressorTelemetryKeys.INPUT_DBFS,
        CompressorTelemetryKeys.GAIN_REDUCTION_DB,
        CompressorTelemetryKeys.MOMENTARY_LUFS,
    )
    LIMITER_TELEMETRY_KEYS: tuple[str, ...] = (
        LimiterTelemetryKeys.CEILING_DBFS,
        LimiterTelemetryKeys.OUTPUT_TRUE_PEAK_DBTP,
        LimiterTelemetryKeys.LATENCY_SAMPLES,
    )
