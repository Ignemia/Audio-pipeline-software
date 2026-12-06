"""Tests verifying Compressor and PeakLimiter offline CLI renders match golden vectors."""

import json
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.dsp_cli import CliConstants, CliExitCode, NodeCliRunner
from src.dsp_core import NodeConfigMode
from src.dsp_nodes.compressor import CompressorNode, CompressorParamKeys
from src.dsp_nodes.limiter import LimiterParamKeys, PeakLimiterNode
from tests.golden import GoldenConstants, GoldenSignalFactory, GoldenVectorSuite
from tests.support.cli_test_helper import CliTestHelper


class TestDynamicsCliMatchesGolden:
    """comp/limiter CLI renders equal their frozen Task 12-002B golden arrays."""

    @staticmethod
    def c_CliMatchesGolden(
        tmp_path: Path,
        golden: dict[str, np.ndarray],
        node_class: type,
        param_keys: type,
        case: str,
        params: dict,
        mode: str | None,
    ) -> bool:
        """Run one dynamics case through the offline CLI and compare against golden array."""
        try:
            signal = GoldenSignalFactory.s_DynamicsBursts(GoldenConstants.NODE_SAMPLES)
            in_wav = CliTestHelper.s_WriteWav(tmp_path / f"{case}_in.wav", signal)
            payload = dict(params)
            if mode is not None:
                payload = {CliConstants.SETTINGS_MODE_KEY: mode, **payload}
            settings = tmp_path / f"{case}.json"
            settings.write_text(json.dumps(payload))
            out_wav = tmp_path / f"{case}_out.wav"
            code = NodeCliRunner.s_Run(
                node_class,
                ["-i", str(in_wav), "-o", str(out_wav), "-p", str(settings)],
                param_keys,
            )
            assert code == CliExitCode.OK.value
            _, cli_out = wavfile.read(str(out_wav))
            expected = golden[GoldenConstants.OUT_PREFIX + case]
            usable = (GoldenConstants.NODE_SAMPLES // GoldenConstants.BLOCK) * GoldenConstants.BLOCK
            np.testing.assert_allclose(
                cli_out[:usable],
                expected[:usable],
                rtol=GoldenConstants.REL_TOL,
                atol=GoldenConstants.ABS_TOL,
                err_msg=case,
            )
            return True
        except Exception:
            raise
        finally:
            pass

    def test_compressor_basic_and_advanced_cli_equal_golden(self, tmp_path: Path) -> None:
        """Verify CompressorNode Basic and Advanced CLI renders equal golden baselines."""
        try:
            golden = GoldenVectorSuite.s_DynamicsCases()
            assert self.c_CliMatchesGolden(
                tmp_path,
                golden,
                CompressorNode,
                CompressorParamKeys,
                GoldenConstants.COMP_BASIC_CASE,
                GoldenConstants.COMP_BASIC_PARAMS,
                None,
            )
            assert self.c_CliMatchesGolden(
                tmp_path,
                golden,
                CompressorNode,
                CompressorParamKeys,
                GoldenConstants.COMP_ADV_CASE,
                GoldenConstants.COMP_ADV_PARAMS,
                NodeConfigMode.ADVANCED.value,
            )
        except Exception:
            raise
        finally:
            pass

    def test_limiter_fast_and_smooth_cli_equal_golden(self, tmp_path: Path) -> None:
        """Verify PeakLimiterNode Fast and Smooth CLI renders equal golden baselines."""
        try:
            golden = GoldenVectorSuite.s_DynamicsCases()
            assert self.c_CliMatchesGolden(
                tmp_path,
                golden,
                PeakLimiterNode,
                LimiterParamKeys,
                GoldenConstants.LIMITER_FAST_CASE,
                GoldenConstants.LIMITER_FAST_PARAMS,
                None,
            )
            assert self.c_CliMatchesGolden(
                tmp_path,
                golden,
                PeakLimiterNode,
                LimiterParamKeys,
                GoldenConstants.LIMITER_SMOOTH_CASE,
                GoldenConstants.LIMITER_SMOOTH_PARAMS,
                None,
            )
        except Exception:
            raise
        finally:
            pass
