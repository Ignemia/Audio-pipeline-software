"""Integration: speech_gate mid-chain in the real pipeline (placement after aec and gate)."""

import numpy as np
import pytest

from src.app import DefaultPipelineCatalog
from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_core import NodeIds, TelemetryKeys
from src.dsp_graph import AudioPipelineService
from src.dsp_inference import ModelAssetId
from src.dsp_nodes.speech_gate import SpeechGateTelemetryKeys
from tests.integration.integration_constants import IntegrationConstants
from tests.integration.scenario import Scenario
from tests.support.required_model_file import RequiredModelFile

pytestmark = pytest.mark.integration


class TestSpeechGateIntegration:
    """The speech gate of the full workstation graph opens on the voice and closes after it."""

    def test_speech_gate_in_the_pipeline_is_open_on_the_voice_and_closed_in_a_pause(
        self,
    ) -> None:
        """A voice and then room noise: the gate is open in the one and shut in the other."""
        try:
            RequiredModelFile.s_Path(ModelAssetId.SILERO)
            rate, block = IntegrationConstants.RATE, IntegrationConstants.BLOCK
            noise = np.random.default_rng(IntegrationConstants.NOISE_SEED).standard_normal(
                int(IntegrationConstants.PAUSE_SECONDS * rate)
            )
            noise *= 10.0 ** (IntegrationConstants.PAUSE_NOISE_DBFS / 20.0)
            voice = IntegrationConstants.VOICE_MIX * Scenario.s_Near()
            mic = np.concatenate((voice, noise)).astype(np.float32)
            graph = DefaultPipelineCatalog.s_BuildGraph(
                RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.FULL_WORKSTATION)
            )
            pipe = AudioPipelineService(graph_service=graph, sample_rate=rate, buffer_size=block)
            gate = graph.m_get_node(NodeIds.SPEECH_GATE).m_get_data()
            assert gate is not None
            silence = np.zeros(block, dtype=np.float32)
            voice_blocks: list[tuple[bool, float]] = []
            pause_blocks: list[tuple[bool, float]] = []
            windows = (
                (IntegrationConstants.OPEN_SPAN_S, voice_blocks),
                (IntegrationConstants.CLOSED_SPAN_S, pause_blocks),
            )
            for start in range(0, mic.shape[0] - block + 1, block):
                pipe.m_process_block(mic[start : start + block].copy(), silence.copy(), False)
                metrics = gate.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
                for (first_s, last_s), blocks in windows:
                    if first_s * rate <= start < last_s * rate:
                        blocks.append(
                            (
                                bool(metrics[SpeechGateTelemetryKeys.SPEECH_ACTIVE]),
                                float(metrics[SpeechGateTelemetryKeys.GAIN_LINEAR]),
                            )
                        )
            assert voice_blocks and pause_blocks
            assert all(active and gain > 0.99 for active, gain in voice_blocks)
            assert all(not active and gain < 0.01 for active, gain in pause_blocks)
        except Exception:
            raise
        finally:
            pass
