"""Reads a signal between its samples with a polyphase filter, without allocating."""

import numpy as np

from src.dsp_math.clock_drift_constants import ClockDriftConstants
from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.polyphase_kernel_designer import PolyphaseKernelDesigner


class PolyphaseInterpolator:
    """Renders in chunks through work arrays made at construction, so any block size fits."""

    def __init__(self) -> None:
        """Make the work arrays for one chunk; m_configure designs the filter."""
        try:
            chunk, taps = ClockDriftConstants.RENDER_CHUNK, ClockDriftConstants.TAPS
            half = taps // 2
            self.__m_table: np.ndarray = np.zeros((0, taps), dtype=np.float32)
            # One row per output sample: adding arrays of different shape makes numpy allocate.
            self.__m_offsets: np.ndarray = np.tile(
                np.arange(-(half - 1), half + 1, dtype=np.intp), (chunk, 1)
            )
            self.__m_counter: np.ndarray = np.arange(chunk, dtype=np.float64)
            self.__m_position: np.ndarray = np.zeros(chunk, dtype=np.float64)
            self.__m_whole: np.ndarray = np.zeros(chunk, dtype=np.float64)
            self.__m_index: np.ndarray = np.zeros(chunk, dtype=np.intp)
            self.__m_phase: np.ndarray = np.zeros(chunk, dtype=np.intp)
            self.__m_blend: np.ndarray = np.zeros(chunk, dtype=np.float32)
            self.__m_tap_index: np.ndarray = np.zeros((chunk, taps), dtype=np.intp)
            self.__m_samples: np.ndarray = np.zeros((chunk, taps), dtype=np.float32)
            self.__m_kernels: np.ndarray = np.zeros((chunk, taps), dtype=np.float32)
            self.__m_lower: np.ndarray = np.zeros(chunk, dtype=np.float32)
            self.__m_upper: np.ndarray = np.zeros(chunk, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize PolyphaseInterpolator") from exc
        finally:
            pass

    def m_configure(self, src_rate: int, dst_rate: int) -> bool:
        """Design the filter for these rates."""
        try:
            self.__m_table = PolyphaseKernelDesigner.s_FractionalPhases(src_rate, dst_rate)
            return True
        except Exception as exc:
            raise RuntimeError("PolyphaseInterpolator.m_configure failed") from exc
        finally:
            pass

    def __m_locate(self, first: int, count: int, start: float, step: float) -> bool:
        """Split the positions of output samples first.. into input index, phase and blend."""
        try:
            position = self.__m_position[:count]
            whole = self.__m_whole[:count]
            np.add(self.__m_counter[:count], float(first), out=position)
            np.multiply(position, step, out=position)
            np.add(position, start, out=position)
            np.floor(position, out=whole)
            np.copyto(self.__m_index[:count], whole, casting="unsafe")
            np.subtract(position, whole, out=position)
            np.clip(position, DspConstants.ZERO, DspConstants.UNITY, out=position)
            np.multiply(position, float(ClockDriftConstants.PHASES), out=position)
            np.floor(position, out=whole)
            np.clip(whole, DspConstants.ZERO, float(ClockDriftConstants.PHASES - 1), out=whole)
            np.copyto(self.__m_phase[:count], whole, casting="unsafe")
            np.subtract(position, whole, out=position)
            np.copyto(self.__m_blend[:count], position, casting="unsafe")
            return True
        except Exception as exc:
            raise RuntimeError("PolyphaseInterpolator.__m_locate failed") from exc
        finally:
            pass

    def __m_filter_phase(self, out: np.ndarray) -> bool:
        """Filter the collected samples with the phases of this moment."""
        try:
            count = out.shape[0]
            kernels = self.__m_kernels[:count]
            # mode="clip" writes straight into out; the default mode makes a copy first.
            np.take(self.__m_table, self.__m_phase[:count], axis=0, out=kernels, mode="clip")
            np.einsum("ij,ij->i", self.__m_samples[:count], kernels, out=out)
            return True
        except Exception as exc:
            raise RuntimeError("PolyphaseInterpolator.__m_filter_phase failed") from exc
        finally:
            pass

    def m_render_into(
        self, source: np.ndarray, start: float, step: float, out: np.ndarray
    ) -> int:
        """Fill out with source read at start, start + step, ...; return the sample count.

        Raises before m_configure.
        Positions too close to an end of source for the whole filter use the nearest one that fits.
        """
        try:
            half = ClockDriftConstants.TAPS // 2
            last_index = max(half - 1, int(source.shape[0]) - half - 1)
            total = int(out.shape[0])
            for first in range(0, total, ClockDriftConstants.RENDER_CHUNK):
                count = min(ClockDriftConstants.RENDER_CHUNK, total - first)
                self.__m_locate(first, count, start, step)
                index = self.__m_index[:count]
                np.clip(index, half - 1, last_index, out=index)
                tap_index = self.__m_tap_index[:count]
                np.copyto(tap_index, index[:, None])
                np.add(tap_index, self.__m_offsets[:count], out=tap_index)
                np.take(source, tap_index, out=self.__m_samples[:count], mode="clip")
                lower, upper = self.__m_lower[:count], self.__m_upper[:count]
                self.__m_filter_phase(lower)
                np.add(self.__m_phase[:count], 1, out=self.__m_phase[:count])
                self.__m_filter_phase(upper)
                np.subtract(upper, lower, out=upper)
                np.multiply(upper, self.__m_blend[:count], out=upper)
                np.add(lower, upper, out=out[first : first + count])
            return total
        except Exception as exc:
            raise RuntimeError("PolyphaseInterpolator.m_render_into failed") from exc
        finally:
            pass
