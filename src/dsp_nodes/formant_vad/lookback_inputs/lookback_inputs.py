"""What the 16 bands did a moment ago, as further inputs of a network."""

import numpy as np

from src.dsp_nodes.formant_vad.formant_vad_constants import FormantVadConstants as K


class LookbackInputs:
    """For every time W: each band's running average and its running movement.

    With k = hop / W, average += k * (band - average) and
    movement += k * (|band - band before| - movement). A held note moves little, a spoken word
    much. Two numbers per band are enough, so there is no buffer of the past.

    The app gives one hop at a time, training many scenes at once: the last axis are the inputs,
    first the bands, then for each time its averages and its movements.
    """

    def __init__(self, times_ms: tuple[float, ...], scenes: tuple[int, ...] = ()) -> None:
        """Allocate the memory for so many scenes side by side (default: one)."""
        try:
            if any(not 0.0 < time <= K.LOOKBACK_MOST_MS for time in times_ms):
                raise ValueError(f"lookback times {times_ms} are outside the limits")
            self.__m_shares: tuple[float, ...] = tuple(
                min(1.0, K.HOP_MS / time) for time in times_ms
            )
            shape = (*scenes, K.INPUT_COUNT)
            self.__m_before: np.ndarray = np.zeros(shape)
            self.__m_moved: np.ndarray = np.zeros(shape)
            self.__m_change: np.ndarray = np.zeros(shape)
            self.__m_average: list[np.ndarray] = [np.zeros(shape) for _ in times_ms]
            self.__m_movement: list[np.ndarray] = [np.zeros(shape) for _ in times_ms]
            self.__m_begun: bool = False
        except ValueError:
            raise
        except Exception as exc:
            raise RuntimeError("Failed to initialize LookbackInputs") from exc
        finally:
            pass

    @staticmethod
    def s_Count(times: int) -> int:
        """Return how many inputs a network with so many lookback times has."""
        try:
            return K.INPUT_COUNT * (1 + 2 * times)
        except Exception:
            raise
        finally:
            pass

    def m_step(self, inputs: np.ndarray) -> bool:
        """Read this hop's bands and write everything behind them; allocates no arrays."""
        try:
            bands = inputs[..., : K.INPUT_COUNT]
            if not self.__m_begun:
                self.__m_before[...] = bands
                for average in self.__m_average:
                    average[...] = bands
                self.__m_begun = True
            np.subtract(bands, self.__m_before, out=self.__m_moved)
            np.abs(self.__m_moved, out=self.__m_moved)
            self.__m_before[...] = bands
            place = K.INPUT_COUNT
            for share, average, movement in zip(
                self.__m_shares, self.__m_average, self.__m_movement, strict=True
            ):
                for memory, now in ((average, bands), (movement, self.__m_moved)):
                    np.subtract(now, memory, out=self.__m_change)
                    self.__m_change *= share
                    memory += self.__m_change
                    inputs[..., place : place + K.INPUT_COUNT] = memory
                    place += K.INPUT_COUNT
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget the past."""
        try:
            self.__m_begun = False
            for memory in self.__m_movement:
                memory.fill(0.0)
            return True
        except Exception:
            return False
        finally:
            pass
