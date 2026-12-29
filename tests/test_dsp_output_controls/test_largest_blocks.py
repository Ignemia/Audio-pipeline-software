"""The largest blocks that Settings offers pass the level stages like small ones do."""

from collections.abc import Callable

import numpy as np
import pytest

from src.dsp_output_controls import ILevelStage, SafetyLimiter
from tests.support.stage_test_constants import StageTestConstants
from tests.test_dsp_output_controls.utils import Stage_Make_Cap, Stage_Make_Gain

LARGE_BLOCKS = [4096, 8192]


class TestLargestBlocks:
    """The very first block is large, so nothing had the chance to grow before it."""

    @staticmethod
    def c_Gain() -> ILevelStage:
        """A gain stage at +6 dB."""
        try:
            stage = Stage_Make_Gain()
            assert stage.m_set_gain_db(StageTestConstants.SIX_DB).m_is_ok()
            return stage
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Cap() -> ILevelStage:
        """A ceiling at -6 dB."""
        try:
            stage = Stage_Make_Cap(StageTestConstants.SMOOTH_MS)
            assert stage.m_set_cap_db(-StageTestConstants.SIX_DB).m_is_ok()
            return stage
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Limiter() -> ILevelStage:
        """A limiter with its own start values."""
        try:
            return SafetyLimiter(sample_rate=StageTestConstants.RATE)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Sound(block: int) -> np.ndarray:
        """Two blocks of noise, much too loud in every second 1000 samples."""
        try:
            noise = np.random.default_rng(9).uniform(-0.3, 0.3, 2 * block)
            noise[(np.arange(noise.shape[0]) // 1000) % 2 == 1] *= 8.0
            return noise.astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", LARGE_BLOCKS)
    @pytest.mark.parametrize("make_stage", [c_Gain, c_Cap, c_Limiter])
    def test_a_large_first_block_sounds_like_small_ones(
        self, make_stage: Callable[[], ILevelStage], block: int
    ) -> None:
        """Every sample is the same as with blocks of 128, and the stage really acts."""
        try:
            sound = self.c_Sound(block)
            rendered: list[np.ndarray] = []
            for size in (block, StageTestConstants.BLOCK):
                stage = make_stage()
                out = sound.copy()
                for start in range(0, out.shape[0], size):
                    assert stage.m_process_inplace(out[start : start + size], size)
                rendered.append(out)
            np.testing.assert_allclose(rendered[0], rendered[1], atol=1e-6)
            for half in (slice(0, block), slice(block, None)):
                assert not np.allclose(rendered[0][half], sound[half], atol=1e-3)
        except Exception:
            raise
        finally:
            pass
