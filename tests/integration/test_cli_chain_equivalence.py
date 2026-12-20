"""Integration test comparing offline node CLI chain against in-process chain."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from scipy.io import wavfile

from src.dsp_cli import CliExitCode, NodeCliRunner
from src.dsp_core import NodeIds
from src.dsp_nodes.aec import EchoCancellationNode
from src.dsp_nodes.compressor import CompressorNode, CompressorParamKeys
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.highpass import HighPassFilterNode, HpfParamKeys
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.dsp_nodes.limiter import LimiterParamKeys, PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from tests.integration.integration_constants import IntegrationConstants
from tests.integration.scenario import Scenario
from tests.integration.utils import Integration_Run_Node
from tests.support import SampleAudio

pytestmark = pytest.mark.integration


class TestCliChainEquivalence:
    """Running the nodes through the offline CLI equals running them in process."""

    @staticmethod
    def c_ChainParams() -> dict[str, dict[str, object]]:
        """Per-node payloads shared by the CLI run and the in-process chain."""
        try:
            return {
                NodeIds.INPUT: {IoNodeParamKeys.TRIM: IntegrationConstants.MIC_TRIM_DB},
                NodeIds.GATE: {
                    GateParamKeys.THRESH: IntegrationConstants.GATE_THRESH,
                    GateParamKeys.CLOSE_THRESH: IntegrationConstants.GATE_CLOSE,
                },
                NodeIds.HPF: {
                    HpfParamKeys.CUTOFF: IntegrationConstants.HPF_CUTOFF_HZ,
                    HpfParamKeys.SLOPE: IntegrationConstants.HPF_SLOPE,
                },
                NodeIds.COMP: {
                    CompressorParamKeys.WHISPER_BOOST: IntegrationConstants.COMP_WHISPER_BOOST_DB,
                    CompressorParamKeys.YELL_TAME: IntegrationConstants.COMP_YELL_TAME_PCT,
                    CompressorParamKeys.TARGET_VOL: IntegrationConstants.COMP_TARGET_VOL_DB,
                },
                NodeIds.LIMITER: {
                    LimiterParamKeys.CEILING: IntegrationConstants.LIMITER_CEILING_DB,
                    LimiterParamKeys.RELEASE: IntegrationConstants.LIMITER_RELEASE_MS,
                },
                NodeIds.OUTPUT: {IoNodeParamKeys.GAIN: IntegrationConstants.OUT_GAIN_DB},
            }
        except Exception:
            return {}
        finally:
            pass

    @staticmethod
    def c_Configured(node_class: type, params: dict[str, object]) -> Any:
        """Build one node and apply its settings in the same order the CLI applies them."""
        try:
            node = node_class(sample_rate=IntegrationConstants.RATE)
            for key, value in params.items():
                assert node.m_set_parameter(key, value).m_is_ok(), key
            return node
        except Exception:
            raise
        finally:
            pass

    def test_cli_chain_equals_in_process_chain(self, tmp_path: Path) -> None:
        """Verify sequential CLI execution matches in-process node chain."""
        try:
            mic = Scenario.s_Mic()
            ref = Scenario.s_Reference()[: mic.shape[0]]
            params = self.c_ChainParams()
            expected = Integration_Run_Node(
                self.c_Configured(MicInputNode, params[NodeIds.INPUT]), mic
            )
            expected = Integration_Run_Node(
                EchoCancellationNode(sample_rate=IntegrationConstants.RATE), expected, ref
            )
            expected = Integration_Run_Node(
                self.c_Configured(NoiseGateNode, params[NodeIds.GATE]), expected
            )
            expected = Integration_Run_Node(
                self.c_Configured(HighPassFilterNode, params[NodeIds.HPF]), expected
            )
            expected = Integration_Run_Node(
                self.c_Configured(CompressorNode, params[NodeIds.COMP]), expected
            )
            expected = Integration_Run_Node(
                self.c_Configured(PeakLimiterNode, params[NodeIds.LIMITER]), expected
            )
            expected = Integration_Run_Node(
                self.c_Configured(VirtualOutputNode, params[NodeIds.OUTPUT]), expected
            )
            ref_wav = SampleAudio.s_WriteWav(tmp_path / "ref.wav", ref)
            current = SampleAudio.s_WriteWav(tmp_path / "stage0.wav", mic)
            for step, (node_id, node_class, keys) in enumerate(
                IntegrationConstants.NODE_FLAGS, start=1
            ):
                out = tmp_path / f"stage{step}.wav"
                args = ["-i", str(current), "-o", str(out)]
                if node_id in params:
                    settings = tmp_path / f"{node_id}.json"
                    settings.write_text(json.dumps(params[node_id]))
                    args += ["-p", str(settings)]
                if node_id == NodeIds.AEC:
                    args += ["-r", str(ref_wav)]
                assert NodeCliRunner.s_Run(node_class, args, keys) == CliExitCode.OK.value
                current = out
            _, got = wavfile.read(str(current))
            np.testing.assert_allclose(got, expected, atol=IntegrationConstants.CHAIN_ATOL)
        except Exception:
            raise
        finally:
            pass
