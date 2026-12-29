"""Feeds a signal through a block processor, the one way every test helper does it."""

from collections.abc import Callable

import numpy as np


class BlockRunner:
    """Processes every sample; a last block shorter than the rest is processed too."""

    @staticmethod
    def s_Run(
        process: Callable[[np.ndarray], np.ndarray],
        signal: np.ndarray,
        block: int,
        on_block: Callable[[int], bool] | None = None,
        out_dtype: type[np.floating] | None = None,
    ) -> np.ndarray:
        """Return the joined output; on_block(index) runs before each block.

        out_dtype None keeps the type of the signal.
        """
        try:
            out = np.empty(signal.shape, dtype=out_dtype or signal.dtype)
            for index, start in enumerate(range(0, signal.shape[0], block)):
                if on_block is not None:
                    on_block(index)
                chunk = signal[start : start + block].copy()
                out[start : start + chunk.shape[0]] = process(chunk)
            return out
        except Exception:
            raise
        finally:
            pass
