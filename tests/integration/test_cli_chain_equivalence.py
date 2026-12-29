"""Integration test comparing offline node CLI chain against in-process chain."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from scipy.io import wavfile

from src.dsp_cli import CliExitCode, NodeCliRunner
from src.dsp_core import IFixedModelNode, NodeIds
from src.dsp_nodes.compressor import CompressorParamKeys
from src.dsp_nodes.eq import EqParamKeys
from src.dsp_nodes.gate import GateParamKeys
from src.dsp_nodes.highpass import HpfParamKeys
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.dsp_nodes.limiter import LimiterParamKeys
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
                NodeIds.EQ: {EqParamKeys.GAINS: list(IntegrationConstants.EQ_GAINS)},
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
            raise  # an empty result would compare two chains on default settings
        finally:
            pass

    @staticmethod
    def c_Configured(node_class: type, params: dict[str, object]) -> Any:
        """Build one node and apply its settings in the order the CLI applies them."""
        try:
            node = node_class(sample_rate=IntegrationConstants.RATE)
            for key, value in params.items():
                assert node.m_set_parameter(key, value).m_is_ok(), key
            if isinstance(node, IFixedModelNode):
                assert node.m_load_engine().m_is_ok()  # as the CLI does before it renders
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
            expected = mic
            for node_id, node_class, _ in IntegrationConstants.NODE_FLAGS:
                expected = Integration_Run_Node(
                    self.c_Configured(node_class, params.get(node_id, {})),
                    expected,
                    ref if node_id == NodeIds.AEC else None,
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
