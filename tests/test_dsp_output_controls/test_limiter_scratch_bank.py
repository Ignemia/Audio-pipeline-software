"""LimiterScratchBank: buffers are reused until a block is larger than ever before."""

import numpy as np

from src.dsp_output_controls import LimiterScratchBank


class TestLimiterScratchBank:
    """All eleven work arrays grow together."""

    @staticmethod
    def c_Buffers(bank: LimiterScratchBank) -> dict[str, np.ndarray]:
        """Return the bank's arrays by attribute name."""
        try:
            return {name: value for name, value in vars(bank).items() if name.endswith("_buf")}
        except Exception:
            raise
        finally:
            pass

    def test_a_block_that_fits_allocates_nothing(self) -> None:
        """The audio thread gets the same arrays back."""
        try:
            bank = LimiterScratchBank(256)
            before = self.c_Buffers(bank)
            assert len(before) == 11 and bank.m_ensure(256) and bank.m_ensure(1)
            after = self.c_Buffers(bank)
            assert all(after[name] is array for name, array in before.items())
        except Exception:
            raise
        finally:
            pass

    def test_a_larger_block_grows_every_array(self) -> None:
        """Types stay, sizes cover the block and the linear gain stays at unity."""
        try:
            bank = LimiterScratchBank(256)
            kinds = {name: array.dtype for name, array in self.c_Buffers(bank).items()}
            assert bank.m_ensure(1000)
            grown = self.c_Buffers(bank)
            assert all(array.shape[0] >= 1000 for array in grown.values())
            assert {name: array.dtype for name, array in grown.items()} == kinds
            np.testing.assert_array_equal(bank.m_gain_lin_buf, 1.0)
        except Exception:
            raise
        finally:
            pass
