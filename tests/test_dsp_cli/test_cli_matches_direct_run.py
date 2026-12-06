"""Tests verifying offline node CLI renders match S0 golden arrays."""

from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.dsp_cli import CliExitCode, NodeCliRunner
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from tests.golden import GoldenConstants, GoldenSignalFactory, GoldenVectorSuite
from tests.support.cli_test_helper import CliTestHelper


class TestCliMatchesDirectRun:
    """CLI output equals the S0 golden render of the same node and input."""

    def test_gate_cli_equals_golden(self, tmp_path: Path) -> None:
        """Verify NoiseGateNode CLI render matches frozen golden gate output."""
        try:
            vocal = GoldenSignalFactory.s_VocalLike(GoldenConstants.NODE_SAMPLES)
            in_wav = CliTestHelper.s_WriteWav(tmp_path / "in.wav", vocal)
            out_wav = tmp_path / "out.wav"
            code = NodeCliRunner.s_Run(
                NoiseGateNode, ["-i", str(in_wav), "-o", str(out_wav)], GateParamKeys
            )
            assert code == CliExitCode.OK.value
            _, cli_out = wavfile.read(str(out_wav))
            golden = GoldenVectorSuite.s_NodeCases()[
                GoldenConstants.OUT_PREFIX + GoldenConstants.GATE_CASE
            ]
            usable = (GoldenConstants.NODE_SAMPLES // GoldenConstants.BLOCK) * GoldenConstants.BLOCK
            np.testing.assert_allclose(
                cli_out[:usable],
                golden[:usable],
                rtol=GoldenConstants.REL_TOL,
                atol=GoldenConstants.ABS_TOL,
            )
        except Exception:
            raise
        finally:
            pass
