"""Libraries scanned and explicit node-package public-name snapshots (refactor stage S4.3)."""


class LayoutRules:
    """Libraries scanned and the explicit list of files allowed to hold several small classes."""

    LIBRARIES: tuple = (
        "dsp_core",
        "dsp_math",
        "dsp_graph",
        "dsp_nodes",
        "dsp_output_controls",
        "dsp_inference",
        "dsp_cli",
    )
    ALLOWED_MULTI_CLASS: frozenset = frozenset()
    AEC_NAMES: frozenset = frozenset(
        {
            "AecDelayMode",
            "AecOperatingState",
            "AecConstants",
            "AecParamKeys",
            "AecTelemetryKeys",
            "AecPresetCatalog",
            "BulkDelayEstimator",
            "DoubleTalkDetector",
            "PbfdafEchoCanceller",
            "StationaryPsdTracker",
            "ClosedLoopHowlSuppressor",
            "SpectralPostFilterService",
            "EchoCancellationNode",
        }
    )
    GATE_NAMES: frozenset = frozenset(
        {
            "GateState",
            "GateDetectMode",
            "GateConstants",
            "GateParamKeys",
            "GateTelemetryKeys",
            "GatePresetCatalog",
            "GateSidechainFilter",
            "AmbientNoiseFloorTracker",
            "GateLevelDetector",
            "NoiseGateStateMachine",
            "NoiseGateNode",
        }
    )
    COMP_NAMES: frozenset = frozenset(
        {
            "CompressorDetectMode",
            "CompressorPresetId",
            "CompressorParamKeys",
            "CompressorTelemetryKeys",
            "CompressorConstants",
            "CompressorPresetCatalog",
            "EffectiveCompressorProfile",
            "SoftKneeGainComputer",
            "CompressorMacroMapper",
            "CompressorSidechainFilter",
            "CompressorLevelDetector",
            "CompressorBallisticsSmoother",
            "CompressorNode",
        }
    )
    HPF_NAMES: frozenset = frozenset(
        {
            "HpfSlopeOrder",
            "HpfPresetId",
            "HpfConstants",
            "HpfParamKeys",
            "HpfTelemetryKeys",
            "HpfPresetCatalog",
            "HpfParameterConfig",
            "HighPassFilterNode",
        }
    )
    LIMITER_NAMES: frozenset = frozenset(
        {
            "LimiterReactionMode",
            "LimiterPresetId",
            "LimiterParamKeys",
            "LimiterTelemetryKeys",
            "LimiterConstants",
            "LimiterPresetCatalog",
            "PeakLimiterNode",
        }
    )
