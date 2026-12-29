"""Copies into and out of a ring array, around its end."""

import numpy as np


class RingCopy:
    """The two-piece copy every ring buffer needs; the caller keeps the cursors."""

    @staticmethod
    def s_CopyIn(ring: np.ndarray, start: int, src: np.ndarray, count: int) -> int:
        """Copy src[:count] into ring from index start on; count <= len(ring)."""
        try:
            first = min(count, ring.shape[0] - start)
            np.copyto(ring[start : start + first], src[:first], casting="unsafe")
            if count > first:
                np.copyto(ring[: count - first], src[first:count], casting="unsafe")
            return count
        except Exception as exc:
            raise RuntimeError("RingCopy.s_CopyIn failed") from exc
        finally:
            pass

    @staticmethod
    def s_CopyOut(ring: np.ndarray, start: int, dst: np.ndarray, count: int) -> int:
        """Copy count samples of ring from index start on into dst[:count]."""
        try:
            first = min(count, ring.shape[0] - start)
            np.copyto(dst[:first], ring[start : start + first], casting="unsafe")
            if count > first:
                np.copyto(dst[first:count], ring[: count - first], casting="unsafe")
            return count
        except Exception as exc:
            raise RuntimeError("RingCopy.s_CopyOut failed") from exc
        finally:
            pass
