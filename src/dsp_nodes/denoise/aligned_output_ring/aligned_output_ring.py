"""Cleaned samples waiting for the audio thread, each at the place of its input sample."""

import numpy as np

from src.dsp_math import SpscRingBuffer
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants


class AlignedOutputRing:
    """Sample n of the output always belongs to sample n of the input since the stream started.

    So a late engine can never shift the voice in time: late samples are skipped. A failed hop is
    written as well and marked in a second ring. The worker thread calls m_begin_stream, m_write
    and m_has_new_misses; everything else belongs to the audio thread.
    """

    def __init__(self, largest_hop: int) -> None:
        """largest_hop is the most samples of one m_write."""
        try:
            self.__m_output: SpscRingBuffer = SpscRingBuffer(DenoiseConstants.RING_CAPACITY)
            self.__m_marks: SpscRingBuffer = SpscRingBuffer(DenoiseConstants.RING_CAPACITY)
            self.__m_mark_block: np.ndarray = np.zeros(
                DenoiseConstants.MAX_BLOCK_SAMPLES, np.float32
            )
            self.__m_mark_hop: np.ndarray = np.zeros(largest_hop, np.float32)
            self.__m_position: int = 0
            self.__m_base: int = 0
            self.__m_mark_base: int = 0  # another place only after a write that failed halfway
            self.__m_first_voice: int = 0  # output before it is only the start-up of the model
            self.__m_missing: bool = False
            self.__m_missed: int = 0
            self.__m_seen_missed: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize AlignedOutputRing") from exc
        finally:
            pass

    def m_restart(self, first_voice: int) -> bool:
        """Audio thread: count the input from zero; m_pull skips all before first_voice."""
        try:
            self.__m_position = 0
            self.__m_first_voice = first_voice
            self.__m_missing = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_advance(self, sample_count: int) -> bool:
        """Audio thread: so many more input samples were queued for the engine."""
        try:
            self.__m_position += sample_count
            return True
        except Exception:
            return False
        finally:
            pass

    def m_report_lost_input(self) -> bool:
        """Audio thread: a block could not be queued."""
        try:
            self.__m_missing = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_pull(self, out: np.ndarray, sample_count: int, lag: int) -> int:
        """Audio thread: write the block that is lag samples old; returns its usable length.

        Before a fresh stream there was nothing, so its first block may begin with silence. A
        stream that starts mid-voice waits: the microphone covers that part.
        """
        try:
            start = self.__m_position - sample_count - lag
            silent = max(0, -start) if self.__m_first_voice == 0 else 0
            if start + silent < self.__m_first_voice or silent >= sample_count:
                return 0
            out[:silent] = 0.0
            cleaned = self.__m_pull_cleaned(out[silent:sample_count], start + silent)
            return silent + cleaned if cleaned > 0 else 0
        except Exception:
            return 0
        finally:
            pass

    def __m_pull_cleaned(self, out: np.ndarray, start: int) -> int:
        """Fill out with the cleaned samples from input sample start; returns how many are good."""
        try:
            sample_count = out.shape[0]
            target = self.__m_base + start
            ready = min(sample_count, self.__m_output.m_get_write_position() - target)
            self.__m_output.m_skip_to(target)
            self.__m_marks.m_skip_to(self.__m_mark_base + start)
            if ready <= 0:
                self.__m_missing = True
                self.__m_missed += 1
                return 0
            marks = self.__m_mark_block[:ready]
            self.__m_output.m_read_into(out[:ready])
            self.__m_marks.m_read_into(marks)
            self.__m_missing = ready < sample_count
            if self.__m_missing:
                self.__m_missed += 1
            return ready if marks.min() > 0.0 else int(marks.argmin())
        except Exception:
            return 0
        finally:
            pass

    def m_is_missing(self) -> bool:
        """Return True while the last block was not complete in time."""
        try:
            return self.__m_missing
        except Exception:
            return True
        finally:
            pass

    def m_begin_stream(self) -> bool:
        """Worker thread: the output of the new stream begins here."""
        try:
            self.__m_base = self.__m_output.m_get_write_position()
            self.__m_mark_base = self.__m_marks.m_get_write_position()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_write(self, samples: np.ndarray, good: bool) -> bool:
        """Worker thread: queue a cleaned hop with its good or bad marks.

        False when it was not taken whole: the output is out of line until the next stream.
        """
        try:
            count = samples.shape[0]
            marks = self.__m_mark_hop[:count]
            marks.fill(1.0 if good else 0.0)
            # the marks go before the audio: the reader trusts the audio position
            is_marked = self.__m_marks.m_write(marks) == count
            return self.__m_output.m_write(samples) == count and is_marked
        except Exception as exc:
            raise RuntimeError(f"Denoise output failed: {exc}") from exc
        finally:
            pass

    def m_has_new_misses(self) -> bool:
        """Worker thread: return True when a block came late since the last call."""
        try:
            late = self.__m_missed != self.__m_seen_missed
            self.__m_seen_missed = self.__m_missed
            return late
        except Exception:
            return False
        finally:
            pass
