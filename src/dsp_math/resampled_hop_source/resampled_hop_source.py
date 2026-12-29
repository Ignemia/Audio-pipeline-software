"""Turns blocks at one sample rate into fixed-size hops at another."""

from collections.abc import Iterator

import numpy as np

from src.dsp_math.mono_hop_framer import MonoHopFramer
from src.dsp_math.streaming_resampler import StreamingResampler


class ResampledHopSource:
    """Resample -> frame -> hand out hop by hop, for a worker that runs a model per hop.

    The owner keeps the resampler and the framer and configures and resets them itself.
    """

    def __init__(self, resampler: StreamingResampler, framer: MonoHopFramer) -> None:
        """Take over the two stages of the chain."""
        try:
            self.__m_resampler: StreamingResampler = resampler
            self.__m_framer: MonoHopFramer = framer
        except Exception as exc:
            raise RuntimeError("Failed to initialize ResampledHopSource") from exc
        finally:
            pass

    def m_hops(self, samples: np.ndarray, hop_out: np.ndarray) -> Iterator[None]:
        """Copy each complete hop into hop_out and yield once for it.

        What does not fill a hop stays queued for the next block. Raises when the chain fails.
        """
        try:
            if not self.__m_resampler.m_is_identity():
                samples = self.__m_resampler.m_process_shared(samples)
            position = 0
            total = int(samples.shape[0])
            while position < total:
                position += self.__m_framer.m_push(samples[position:], total - position)
                while self.__m_framer.m_pop_hop(hop_out):
                    yield None
        except Exception as exc:
            raise RuntimeError("ResampledHopSource.m_hops failed") from exc
        finally:
            pass
