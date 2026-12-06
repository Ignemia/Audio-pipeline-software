"""Speech Gate CLI: guarded entry point and deterministic offline (SYNCHRONOUS) rendering."""

import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.dsp_cli import CliExitCode
from tests.golden import GoldenSignalFactory
from tests.support.cli_test_constants import CliTestConstants
from tests.support.cli_test_helper import CliTestHelper
from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K


class TestSpeechGateCli:
    """Runs the node package as a script on a temporary WAV with the heuristic backend."""

    def test_entry_point_is_deterministic_and_finite(self, tmp_path: Path) -> None:
        """Two subprocess renders are bit-identical, finite, same length as the input."""
        try:
            M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechGateNode")
            wav = CliTestHelper.s_WriteWav(
                tmp_path / "in.wav", GoldenSignalFactory.s_VocalLike(CliTestConstants.SAMPLES)
            )
            cfg = tmp_path / "p.json"
            cfg.write_text(json.dumps({K.KEY_BACKEND: K.BACKEND_HEURISTIC}), encoding="utf-8")
            outs = []
            for name in ("a.wav", "b.wav"):
                out = tmp_path / name
                proc = CliTestHelper.s_RunEntry(
                    "speech_gate", ["-i", str(wav), "-o", str(out), "-p", str(cfg)], tmp_path
                )
                assert proc.returncode == CliExitCode.OK.value, proc.stderr
                rate, data = wavfile.read(str(out))
                assert rate == CliTestConstants.RATE and data.shape[0] == CliTestConstants.SAMPLES
                assert np.isfinite(data).all()
                outs.append(data)
            np.testing.assert_array_equal(outs[0], outs[1])
        except Exception:
            raise
        finally:
            pass

    def test_help_exits_zero(self, tmp_path: Path) -> None:
        """--help works from an unrelated working directory."""
        try:
            M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechGateNode")
            proc = CliTestHelper.s_RunEntry("speech_gate", ["--help"], tmp_path)
            assert proc.returncode == CliExitCode.OK.value and "--input" in proc.stdout
        except Exception:
            raise
        finally:
            pass
