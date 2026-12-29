"""Loads the detectors the benchmark command compares."""

from pathlib import Path

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate import (
    HeuristicVadRunner,
    IVadHopScorer,
    ResonantCnnRunner,
    SileroVadRunner,
)
from tools.vad_training.vad_training_constants import VadTrainingConstants
from tools.vad_training.webrtc_vad_runner import WebrtcVadRunner


class BenchmarkRunnerLoader:
    """The trained model, and Silero, WebRTC VAD and the heuristic as far as they are there."""

    @staticmethod
    def s_Load(model: Path) -> ServiceResult[dict[str, IVadHopScorer]]:
        """Return the runners by report name; ERROR when the requested model cannot be loaded."""
        try:
            cnn = ResonantCnnRunner()
            loaded = cnn.m_load(str(model))
            if loaded.m_is_err():
                return loaded.m_as_error()
            runners: dict[str, IVadHopScorer] = {
                VadTrainingConstants.BENCHMARK_MODEL_KEY: cnn,
                "heuristic": HeuristicVadRunner(),
            }
            silero, webrtc = SileroVadRunner(), WebrtcVadRunner()
            if silero.m_load("").m_is_ok():
                runners[VadTrainingConstants.BENCHMARK_REFERENCE_KEY] = silero
            if webrtc.m_load().m_is_ok():
                runners["webrtc"] = webrtc
            return ServiceResult.s_Ok(runners, "runners loaded")
        except Exception as exc:
            return ServiceResult.s_Err(f"Loading the runners failed: {exc}", StatusCode.ERROR)
        finally:
            pass
