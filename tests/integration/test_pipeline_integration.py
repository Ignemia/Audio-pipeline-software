"""Multi-module integration smokes on real vocal audio for the pipeline."""

import numpy as np
import pytest

from src.config import RuntimeEnvironmentMode
from src.dsp_core import NodeIds
from src.dsp_math import LevelMeter
from src.dsp_nodes.aec import EchoCancellationNode
from src.dsp_nodes.compressor import CompressorNode
from src.dsp_nodes.eq import EqNode, EqParamKeys
from src.dsp_nodes.gate import NoiseGateNode
from src.dsp_nodes.highpass import HighPassFilterNode
from src.dsp_nodes.limiter import PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.speech_gate import SpeechGateNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from tests.integration.integration_constants import IntegrationConstants
from tests.integration.scenario import Scenario
from tests.integration.utils import Integration_Run_Node, Integration_Run_Pipeline

pytestmark = pytest.mark.integration


class TestFullPipeline:
    """The default graph on real audio with a far-end reference."""

    def test_full_workstation_pipeline_is_finite_bounded_and_deterministic(self) -> None:
        """Verify full workstation pipeline runs deterministically and stays bounded."""
        try:
            mic = Scenario.s_Mic()
            ref = Scenario.s_Reference()[: mic.shape[0]]
            first, graph = Integration_Run_Pipeline(
                RuntimeEnvironmentMode.FULL_WORKSTATION, mic, ref
            )
            second, _ = Integration_Run_Pipeline(
                RuntimeEnvironmentMode.FULL_WORKSTATION, mic, ref
            )
            assert (
                np.isfinite(first).all()
                and float(np.max(np.abs(first))) <= IntegrationConstants.PEAK_LIMIT
            )
            np.testing.assert_array_equal(first, second)
            assert LevelMeter.s_Rms(first, np.float64) > 0.0
            for node in graph.m_get_all_nodes():
                assert isinstance(node.m_get_telemetry().m_to_dict(), dict)
        except Exception:
            raise
        finally:
            pass

    def test_implemented_only_pipeline_matches_node_chain_in_process(self) -> None:
        """Verify implemented-only pipeline matches explicit sequential node execution."""
        try:
            mic = Scenario.s_Mic()
            ref = Scenario.s_Reference()[: mic.shape[0]]
            curve: dict[str, object] = {EqParamKeys.GAINS: IntegrationConstants.EQ_GAINS}
            pipeline_out, _ = Integration_Run_Pipeline(
                RuntimeEnvironmentMode.IMPLEMENTED_ONLY, mic, ref, {NodeIds.EQ: curve}
            )
            equalizer = EqNode(sample_rate=IntegrationConstants.RATE)
            assert equalizer.m_apply_parameter_batch(curve).m_is_ok()
            chain = Integration_Run_Node(
                MicInputNode(sample_rate=IntegrationConstants.RATE), mic
            )
            chain = Integration_Run_Node(
                NoiseGateNode(sample_rate=IntegrationConstants.RATE), chain
            )
            chain = Integration_Run_Node(
                EchoCancellationNode(sample_rate=IntegrationConstants.RATE), chain, ref
            )
            chain = Integration_Run_Node(
                HighPassFilterNode(sample_rate=IntegrationConstants.RATE), chain
            )
            chain = Integration_Run_Node(
                SpeechGateNode(sample_rate=IntegrationConstants.RATE), chain
            )
            chain = Integration_Run_Node(equalizer, chain)
            chain = Integration_Run_Node(
                PeakLimiterNode(sample_rate=IntegrationConstants.RATE), chain
            )
            chain = Integration_Run_Node(
                CompressorNode(sample_rate=IntegrationConstants.RATE), chain
            )
            chain = Integration_Run_Node(
                VirtualOutputNode(sample_rate=IntegrationConstants.RATE), chain
            )
            np.testing.assert_allclose(pipeline_out, chain, atol=IntegrationConstants.CHAIN_ATOL)
        except Exception:
            raise
        finally:
            pass
