"""Hides the jump of the voice when the wiring changes."""

import numpy as np

from src.dsp_core import AudioNode
from src.dsp_graph.graph_constants import GraphConstants
from src.dsp_math import FadeCurve, ParametricCrossfader, ScratchBuffer


class WiringChangeFader:
    """Fades from the last sample of the old chain into the new one; adds no delay.

    A blend of the two is never louder than the louder one, so the limiter's ceiling holds.
    """

    def __init__(self, sample_rate: int, buffer_size: int) -> None:
        """Start before the first chain, which begins without a fade."""
        try:
            self.__m_crossfader: ParametricCrossfader = ParametricCrossfader(
                sample_rate,
                GraphConstants.WIRING_FADE_MS,
                buffer_size,
                FadeCurve.RAISED_COSINE,
                sample_type=np.float32,  # as the sound: no conversion buffer per block
            )
            self.__m_nodes: tuple[AudioNode, ...] | None = None
            self.__m_last: float = 0.0
            self.__m_start: float = 0.0  # the sample that the running fade starts from
            self.__m_held: np.ndarray = np.zeros(buffer_size, dtype=np.float32)
            self.__m_joined: np.ndarray = np.zeros(buffer_size, dtype=np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize WiringChangeFader") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Audio starts: nothing played before, so the first block has nothing to join."""
        try:
            self.__m_nodes = None
            self.__m_last = 0.0
            return self.__m_crossfader.m_configure(sample_rate, GraphConstants.WIRING_FADE_MS)
        except Exception:
            return False
        finally:
            pass

    def m_join(self, nodes: tuple[AudioNode, ...], master: np.ndarray) -> np.ndarray:
        """DSP thread: return the master block, blended while a change of nodes fades.

        nodes made the block; none stands for a cut path. master itself is never changed: it can
        be the microphone's own buffer.
        """
        try:
            sample_count = int(master.shape[0])
            if sample_count == 0:
                return master
            if nodes is not self.__m_nodes:
                if self.__m_nodes is not None and nodes != self.__m_nodes:
                    self.__m_start = self.__m_last
                    self.__m_held.fill(self.__m_start)
                    self.__m_crossfader.m_start()
                self.__m_nodes = nodes
            if self.__m_crossfader.m_is_active():
                self.__m_held = ScratchBuffer.s_Ensure(self.__m_held, sample_count, self.__m_start)
                self.__m_joined = ScratchBuffer.s_Ensure(self.__m_joined, sample_count)
                joined = self.__m_joined[:sample_count]
                self.__m_crossfader.m_blend_into(self.__m_held, master, joined, sample_count)
                master = joined
            self.__m_last = float(master[-1])
            return master
        except Exception as exc:
            raise RuntimeError("WiringChangeFader.m_join failed") from exc
        finally:
            pass
