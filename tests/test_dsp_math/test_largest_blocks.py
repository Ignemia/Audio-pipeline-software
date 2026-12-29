"""The largest blocks that Settings offers pass the block classes like small ones do."""

from collections.abc import Callable

import numpy as np
import pytest

from src.dsp_math import AudioHopFramer, CircularDelayLine, FadingDelayLine, MonoHopFramer

HOP = 128
SMALL_BLOCK = 128
LARGE_BLOCKS = [4096, 8192]
DELAY = 700


class TestLargestBlocks:
    """The very first block is large, so nothing had the chance to grow before it."""

    @staticmethod
    def c_Ramp(block: int) -> np.ndarray:
        """Two blocks in which every sample has its own value."""
        try:
            return np.arange(1, 2 * block + 1, dtype=np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_FramedInParts(
        ramp: np.ndarray, block: int, push: Callable[[np.ndarray], int], pop: Callable[[], bool]
    ) -> list[int]:
        """Offer blocks, always handing in again what did not fit; return the counts taken."""
        try:
            taken: list[int] = []
            for start in range(0, ramp.shape[0], block):
                rest = ramp[start : start + block]
                while rest.shape[0] > 0:
                    taken.append(push(rest))
                    assert taken[-1] > 0, "the queue stays full although every hop was taken"
                    rest = rest[taken[-1] :]
                    while pop():
                        pass
            return taken
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", LARGE_BLOCKS)
    def test_mono_framer_loses_nothing_of_a_large_block(self, block: int) -> None:
        """The framer says how much it took, and every sample comes out once and in order."""
        try:
            ramp = self.c_Ramp(block)
            framer = MonoHopFramer(HOP)
            hop = np.zeros(HOP, dtype=np.float32)
            hops: list[np.ndarray] = []

            def pop() -> bool:
                """Take one hop, if there is one."""
                if not framer.m_pop_hop(hop):
                    return False
                hops.append(hop.copy())
                return True

            taken = self.c_FramedInParts(
                ramp, block, lambda rest: framer.m_push(rest, rest.shape[0]), pop
            )
            assert sum(taken) == ramp.shape[0]
            np.testing.assert_array_equal(np.concatenate(hops), ramp)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", LARGE_BLOCKS)
    def test_pair_framer_keeps_a_large_block_in_step(self, block: int) -> None:
        """Microphone and speaker stay sample-exact beside each other."""
        try:
            ramp = self.c_Ramp(block)
            framer = AudioHopFramer(hop_size=HOP)
            first, second = np.zeros(HOP, np.float32), np.zeros(HOP, np.float32)
            hops: list[np.ndarray] = []

            def pop() -> bool:
                """Take one pair of hops, if there is one."""
                if not framer.m_pop_hop_pair(first, second):
                    return False
                hops.append(np.stack((first, second)))
                return True

            taken = self.c_FramedInParts(
                ramp, block, lambda rest: framer.m_push_pair(rest, -rest, rest.shape[0]), pop
            )
            assert sum(taken) == ramp.shape[0]
            np.testing.assert_array_equal(np.concatenate(hops, axis=1), np.stack((ramp, -ramp)))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", LARGE_BLOCKS)
    @pytest.mark.parametrize("delay", [0, 1, DELAY])
    def test_delay_line_with_a_large_first_block(self, block: int, delay: int) -> None:
        """The delayed ramp is exact in one large block, also where the storage has to grow."""
        try:
            ramp = self.c_Ramp(block)
            expected = np.concatenate((np.zeros(delay, np.float32), ramp))[: ramp.shape[0]]
            for reserve in (SMALL_BLOCK, block):
                line = CircularDelayLine(max_delay_samples=DELAY)
                assert line.m_configure(DELAY, block_samples=reserve)
                out = np.zeros_like(ramp)
                for start in range(0, ramp.shape[0], block):
                    part = slice(start, start + block)
                    assert line.m_write_and_read(ramp[part], out[part], delay) == block
                np.testing.assert_array_equal(out, expected)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", LARGE_BLOCKS)
    def test_a_delay_change_sounds_the_same_in_large_blocks(self, block: int) -> None:
        """The blend to another delay does not depend on the block size."""
        try:
            sound = np.random.default_rng(4).uniform(-0.5, 0.5, 2 * block).astype(np.float32)
            rendered: list[np.ndarray] = []
            for size in (block, SMALL_BLOCK):
                line = FadingDelayLine(48000, DELAY, fade_ms=20.0, max_block=size)
                out = np.zeros_like(sound)
                for start in range(0, sound.shape[0], size):
                    part = slice(start, start + size)
                    delay = 0 if start < block else DELAY
                    assert line.m_process_into(sound[part], out[part], delay)
                rendered.append(out)
            np.testing.assert_allclose(rendered[0], rendered[1], atol=1e-6)
            assert not np.array_equal(rendered[0][block:], sound[block:])
        except Exception:
            raise
        finally:
            pass
