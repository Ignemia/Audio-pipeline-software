"""Tests for offline EchoCancellationNode CLI reference-track echo suppression."""

from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.dsp_cli import NodeCliRunner
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from tests.golden import GoldenSignalFactory
from tests.support.cli_test_constants import CliTestConstants
from tests.support.cli_test_helper import CliTestHelper


class TestAecReference:
    """The reference input changes AEC behaviour as the live path does."""

    def test_reference_reduces_echo_energy(self, tmp_path: Path) -> None:
        """Verify passing -r reference reduces echo RMS energy by >= ECHO_LEAD_DB."""
        try:
            n = 96000
            ref = GoldenSignalFactory.s_VocalLike(n, seed=11)
            delay = 2400
            mic = np.zeros(n, dtype=np.float32)
            mic[delay:] = 0.5 * ref[:-delay]
            ref_wav = CliTestHelper.s_WriteWav(tmp_path / "ref.wav", ref)
            mic_wav = CliTestHelper.s_WriteWav(tmp_path / "mic.wav", mic)
            out_with = tmp_path / "with.wav"
            out_without = tmp_path / "without.wav"
            assert (
                NodeCliRunner.s_Run(
                    EchoCancellationNode,
                    ["-i", str(mic_wav), "-o", str(out_with), "-r", str(ref_wav)],
                    AecParamKeys,
                )
                == 0
            )
            assert (
                NodeCliRunner.s_Run(
                    EchoCancellationNode, ["-i", str(mic_wav), "-o", str(out_without)], AecParamKeys
                )
                == 0
            )
            _, y_with = wavfile.read(str(out_with))
            _, y_without = wavfile.read(str(out_without))
            tail = slice(-24000, None)
            assert CliTestHelper.s_Rms(y_with[tail]) < CliTestHelper.s_Rms(y_without[tail]) / (
                10.0 ** (CliTestConstants.ECHO_LEAD_DB / 20.0)
            )
        except Exception:
            raise
        finally:
            pass
