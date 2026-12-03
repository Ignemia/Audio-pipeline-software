"""One-class-per-file layout guard and node package public-name snapshots (refactor stage S4.3)."""

import ast
from pathlib import Path

import src.dsp_nodes.aec as aec_pkg
import src.dsp_nodes.compressor as comp_pkg
import src.dsp_nodes.gate as gate_pkg
import src.dsp_nodes.limiter as limiter_pkg

REPO = Path(__file__).resolve().parents[2]


class LayoutRules:
    """Libraries scanned and the explicit list of files allowed to hold several small classes."""

    LIBRARIES: tuple = (
        "dsp_core",
        "dsp_math",
        "dsp_graph",
        "dsp_nodes",
        "dsp_output_controls",
        "dsp_cli",
    )
    ALLOWED_MULTI_CLASS: frozenset = frozenset(
        {
            "src/dsp_core/node_registry.py",
            "src/dsp_math/biquad_designer.py",
            "src/dsp_math/resampler_constants.py",
            "src/dsp_graph/graph_constants.py",
            "src/dsp_nodes/aec/keys.py",
            "src/dsp_nodes/aec/modes.py",
            "src/dsp_nodes/compressor/keys.py",
            "src/dsp_nodes/compressor/modes.py",
            "src/dsp_nodes/default_node_catalog.py",
            "src/dsp_nodes/gate/keys.py",
            "src/dsp_nodes/gate/modes.py",
            "src/dsp_nodes/limiter/keys.py",
            "src/dsp_nodes/limiter/modes.py",
            "src/dsp_nodes/io_common/constants.py",
            "src/dsp_nodes/passthrough/node.py",
            "src/dsp_output_controls/gain_stage.py",
            "src/dsp_cli/arguments.py",
            "src/dsp_cli/constants.py",
            "src/dsp_cli/models.py",
            "src/dsp_cli/runner.py",
        }
    )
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


class TestModuleLayout:
    """Layout rules."""

    def test_one_class_per_file_except_listed_bundles(self) -> None:
        offenders: list = []
        for lib in LayoutRules.LIBRARIES:
            for path in sorted((REPO / "src" / lib).rglob("*.py")):
                rel = path.relative_to(REPO).as_posix()
                classes = [
                    n.name
                    for n in ast.parse(path.read_text(encoding="utf-8")).body
                    if isinstance(n, ast.ClassDef)
                ]
                if len(classes) > 1 and rel not in LayoutRules.ALLOWED_MULTI_CLASS:
                    offenders.append(f"{rel}: {classes}")
        assert offenders == []

    def test_allowed_list_has_no_stale_entries(self) -> None:
        for rel in LayoutRules.ALLOWED_MULTI_CLASS:
            classes = [
                n
                for n in ast.parse((REPO / rel).read_text(encoding="utf-8")).body
                if isinstance(n, ast.ClassDef)
            ]
            assert len(classes) > 1, rel

    def test_aec_and_gate_public_names_unchanged(self) -> None:
        assert set(aec_pkg.__all__) == LayoutRules.AEC_NAMES
        assert set(gate_pkg.__all__) == LayoutRules.GATE_NAMES
        assert set(comp_pkg.__all__) == LayoutRules.COMP_NAMES
        assert set(limiter_pkg.__all__) == LayoutRules.LIMITER_NAMES
        for name in LayoutRules.AEC_NAMES:
            assert hasattr(aec_pkg, name)
        for name in LayoutRules.GATE_NAMES:
            assert hasattr(gate_pkg, name)
        for name in LayoutRules.COMP_NAMES:
            assert hasattr(comp_pkg, name)
        for name in LayoutRules.LIMITER_NAMES:
            assert hasattr(limiter_pkg, name)
