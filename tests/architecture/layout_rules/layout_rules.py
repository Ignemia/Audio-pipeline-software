"""Explicit node-package public-name snapshots (refactor stage S4.3)."""


class LayoutRules:
    """The public names each node package is expected to export."""

    PUBLIC_NAMES: dict[str, frozenset[str]] = {
        "aec": frozenset(
            {
                "AecDelayMode",
                "AecOperatingState",
                "AecPresetId",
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
        ),
        "catalog_entry": frozenset(
            {"CatalogEntry"}
        ),
        "class_node_factory": frozenset(
            {"ClassNodeFactory"}
        ),
        "compressor": frozenset(
            {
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
        ),
        "default_node_catalog": frozenset(
            {"DefaultNodeCatalog"}
        ),
        "denoise": frozenset(
            {
                "DenoiseConstants",
                "DenoiseEngine",
                "DenoiseEngineChoice",
                "DenoiseEngineFactory",
                "DenoiseEngineId",
                "DenoiseEngineLoader",
                "DenoiseEnginePlanner",
                "DenoiseEngineQualifier",
                "DenoiseFailPolicy",
                "DenoiseGpuPriority",
                "DenoiseHardwareAdvisor",
                "DenoiseHealth",
                "DenoiseInferenceWorker",
                "DenoiseModelMatrix",
                "DenoiseNode",
                "DenoiseOutputCheck",
                "DenoiseParamKeys",
                "DenoiseParameterConfig",
                "DenoisePresetCatalog",
                "DenoisePresetId",
                "DenoisePriorityController",
                "DenoiseSpeedCheck",
                "DenoiseStatusReporter",
                "DenoiseStreamAligner",
                "DenoiseTelemetryKeys",
                "DpdfNetEngine",
                "FastEnhancerEngine",
                "IDenoiseEngineFactory",
                "IDenoiseEnginePlanner",
                "InworldEngine",
                "MlxInworldEngine",
                "PairedHopEngine",
            }
        ),
        "eq": frozenset(
            {
                "EqConstants",
                "EqParamKeys",
                "EqTelemetryKeys",
                "EqSettings",
                "EqDesign",
                "EqParameterConfig",
                "EqParameterRules",
                "EqBandLayout",
                "EqDesigner",
                "EqRemovalDesigner",
                "EqResponseReporter",
                "EqDesignSlot",
                "EqDesignWorker",
                "EqFilterBank",
                "EqPresetCatalog",
                "EqVoicePreset",
                "VoicePitch",
                "EqNode",
            }
        ),
        "gate": frozenset(
            {
                "GateState",
                "GatePresetId",
                "GateConstants",
                "GateParamKeys",
                "GateTelemetryKeys",
                "GatePresetCatalog",
                "GateSidechainFilter",
                "AmbientNoiseFloorTracker",
                "GateLevelDetector",
                "NoiseGateStateMachine",
                "RoomNoiseCalibrator",
                "NoiseGateNode",
            }
        ),
        "highpass": frozenset(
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
        ),
        "io_common": frozenset(
            {
                "IoNodeConstants",
                "IoNodeParamKeys",
                "IoNodeTelemetryKeys",
                "IoPresetCatalog",
                "InputPresetId",
                "OutputPresetId",
            }
        ),
        "limiter": frozenset(
            {
                "LimiterReactionMode",
                "LimiterPresetId",
                "LimiterParamKeys",
                "LimiterTelemetryKeys",
                "LimiterConstants",
                "LimiterPresetCatalog",
                "PeakLimiterNode",
            }
        ),
        "mic_input": frozenset(
            {"MicInputNode"}
        ),
        "node_parameter_rules": frozenset(
            {"NodeParameterRules"}
        ),
        "passthrough": frozenset(
            {
                "PassthroughAudioNode",
                "PassthroughConstants",
            }
        ),
        "speech_gate": frozenset(
            {
                "FailPolicy",
                "GateOutputMode",
                "SpeechGatePresetId",
                "VadBackendId",
                "VadOutputColumn",
                "SpeechGateConstants",
                "SpeechGateParamKeys",
                "SpeechGateTelemetryKeys",
                "SpeechGatePresetCatalog",
                "SpeechGateParameterConfig",
                "SpeechGateStateMachine",
                "SpeechProbabilitySmoother",
                "SpeechLevelGate",
                "StreamingCmvn",
                "IVadHopScorer",
                "CnnFeatureFrontEnd",
                "GateFadeEnvelope",
                "SpeechGateEventRing",
                "VadEdgePublisher",
                "VadModelRunner",
                "ResonantCnnConstants",
                "ResonantCnnRunner",
                "SileroVadRunner",
                "HeuristicVadRunner",
                "IVadRunnerFactory",
                "VadRunnerFactory",
                "VadInferenceWorker",
                "DetectorRunnerHost",
                "SpeechDecisionEngine",
                "SpeechGateBlockReading",
                "SpeechGateStatusReporter",
                "GateOutputStage",
                "SpeechGateNode",
            }
        ),
        "virtual_output": frozenset(
            {"VirtualOutputNode"}
        ),
    }
