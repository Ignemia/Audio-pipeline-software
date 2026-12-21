"""Structural rules for the M13 packages (one class per dir, enums in enums.py, no heavy."""

import ast
from pathlib import Path

from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

ROOT = Path(__file__).resolve().parents[2]
NODE_DIR = ROOT / "src" / "dsp_nodes" / "speech_gate"
SHARED_DIR = ROOT / "src" / "dsp_nodes" / "voice_gate_common"
EXPECTED_CLASS_DIRS = (
    "speech_gate_node",
    "vad_model_runner",
    "silero_vad_runner",
    "heuristic_vad_runner",
    "vad_runner_factory",
    "vad_inference_worker",
    "onnx_session_host",
    "model_asset_locator",
    "speech_gate_constants",
    "speech_gate_param_keys",
    "speech_gate_telemetry_keys",
    "speech_gate_preset_catalog",
)
SHARED_CLASS_DIRS = (
    "gate_fade_envelope",
    "speech_gate_event_ring",
    "speech_gate_state_machine",
    "speech_level_gate",
    "speech_probability_smoother",
    "vad_edge_publisher",
    "voice_gate_constants",
    "voice_gate_param_keys",
    "voice_gate_parameter_config",
    "voice_gate_preset_catalog",
)


class TestSpeechGateLayout:
    """Directory and public-name snapshot for the speech_gate package."""

    def test_one_class_per_directory_and_expected_packages_exist(self) -> None:
        """Each expected class lives in <snake>/<snake>.py with exactly one class; enums only."""
        try:
            M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechGateNode")
            expected = [(NODE_DIR, name) for name in EXPECTED_CLASS_DIRS]
            expected += [(SHARED_DIR, name) for name in SHARED_CLASS_DIRS]
            for folder, name in expected:
                f = folder / name / f"{name}.py"
                assert f.is_file(), f
                tree = ast.parse(f.read_text(encoding="utf-8"))
                classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
                assert len(classes) == 1, f
            assert (NODE_DIR / "enums.py").is_file()
            assert not (NODE_DIR / "keys.py").exists() and not (NODE_DIR / "modes.py").exists()
        except Exception:
            raise
        finally:
            pass

    def test_public_names_snapshot(self) -> None:
        """The package __all__ exports the documented public surface."""
        try:
            pkg = (
                __import__(K.MODULE_NODES, fromlist=["__all__"])
                if M13PlanLoader.s_IsAvailable(K.MODULE_NODES, "SpeechGateNode")
                else None
            )
            if pkg is None:
                M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechGateNode")
                return
            required = {
                "SpeechGateNode",
                "SpeechGateStateMachine",
                "SpeechProbabilitySmoother",
                "GateFadeEnvelope",
                "VadModelRunner",
                "SileroVadRunner",
                "HeuristicVadRunner",
                "VadRunnerFactory",
                "VadInferenceWorker",
                "SpeechGateEventRing",
                "SpeechGateConstants",
                "SpeechGateParamKeys",
                "SpeechGateTelemetryKeys",
                "SpeechGatePresetCatalog",
                "FailPolicy",
                "GateOutputMode",
                "VadBackendId",
                "VadExecutionMode",
            }
            assert required <= set(pkg.__all__)
        except Exception:
            raise
        finally:
            pass

    def test_core_contracts_exist_in_dsp_core_without_node_imports(self) -> None:
        """Contracts live in dsp_core and import nothing from dsp_nodes (dependency inversion)."""
        try:
            M13PlanLoader.s_Require(K.MODULE_CORE, "IVoiceActivitySource")
            for name in ("i_voice_activity_source", "i_async_worker_node", "voice_activity_event"):
                f = ROOT / "src" / "dsp_core" / name / f"{name}.py"
                assert f.is_file(), f
                assert "dsp_nodes" not in f.read_text(encoding="utf-8")
        except Exception:
            raise
        finally:
            pass
