"""The Basic slider "Target Output Volume" moves the level over its whole range."""

import numpy as np

from src.dsp_core import NodeConfigMode
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.compressor import CompressorConstants, CompressorNode, CompressorParamKeys

RATE = 48000
BLOCK = 480
BLOCKS = 40
SETTLE_BLOCKS = 20
TONE_HZ = 300.0  # whole periods in every block
TONE_PEAK_DB = -15.0
STEP_DB = 0.5  # the step of the slider


class TestCompressorTargetVolume:
    """A steady tone through one node per slider position."""

    @staticmethod
    def c_LevelDb(target_vol_db: float) -> float:
        """RMS level in dBFS of the settled output for one slider position."""
        try:
            node = CompressorNode(sample_rate=RATE)
            assert node.m_set_config_mode(NodeConfigMode.BASIC)
            assert node.m_set_parameter(CompressorParamKeys.TARGET_VOL, target_vol_db).m_is_ok()
            t = np.arange(BLOCK * BLOCKS) / RATE
            tone = DspUnitConverter.s_DbToLinear(TONE_PEAK_DB) * np.sin(2.0 * np.pi * TONE_HZ * t)
            blocks = [node.m_process(x.copy()).copy() for x in np.split(np.float32(tone), BLOCKS)]
            settled = np.concatenate(blocks[SETTLE_BLOCKS:])
            return DspUnitConverter.s_LinearToDb(float(np.sqrt(np.mean(np.square(settled)))))
        except Exception:
            raise
        finally:
            pass

    def test_each_step_changes_the_level_by_that_step(self) -> None:
        """No part of the slider is without effect, the lower half included."""
        try:
            targets = np.arange(
                CompressorConstants.MIN_TARGET_VOL_DB,
                CompressorConstants.MAX_TARGET_VOL_DB + STEP_DB,
                STEP_DB,
            )
            levels = [self.c_LevelDb(float(target)) for target in targets]
            np.testing.assert_allclose(np.diff(levels), STEP_DB, atol=0.05)
        except Exception:
            raise
        finally:
            pass
