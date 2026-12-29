"""Hides the places where the sound of an output device breaks off, begins or jumps."""

import numpy as np

from src.audio.master_output_constants import MasterOutputConstants
from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    DspConstants,
    DspUnitConverter,
    FadeCurve,
    ParametricCrossfader,
    SpscRingBuffer,
)


class OutputCutFader:
    """Turns every cut in the sound a device callback plays into a short blend.

    The sound from before the cut goes on and fades out while the sound from after it fades in:

    - m_break_off: the queue is empty. The last samples are played again backwards, so that they
      join without a step, and fade into silence.
    - m_begin: sound comes after silence. A fade-out that still runs ends below it.
    - m_skip: queued sound is left out. The first part of it fades out below the later sound.

    Belongs to the device callback: all memory is taken when the object is made, and a blend may
    last over several callbacks.
    """

    def __init__(self, sample_rate: int) -> None:
        """Take the memory for blends of CUT_FADE_MS at sample_rate."""
        try:
            fade_ms = MasterOutputConstants.CUT_FADE_MS
            rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            frames = max(1, DspUnitConverter.s_MsToSamples(fade_ms, rate))
            self.__m_fader: ParametricCrossfader = ParametricCrossfader(
                rate, fade_ms, frames, FadeCurve.RAISED_COSINE, np.float32
            )
            self.__m_outgoing: np.ndarray = np.zeros(frames, dtype=np.float32)
            self.__m_last: np.ndarray = np.zeros(frames, dtype=np.float32)  # what was played last
            self.__m_silence: np.ndarray = np.zeros(frames, dtype=np.float32)
            self.__m_left: int = 0  # samples until the running blend ends
        except Exception as exc:
            raise RuntimeError(f"Failed initializing OutputCutFader: {exc}") from exc
        finally:
            pass

    def m_is_active(self) -> bool:
        """Return True while a blend runs."""
        try:
            return self.__m_left > 0
        except Exception:
            return False
        finally:
            pass

    def m_play(self, sound: np.ndarray) -> bool:
        """Pass on the next sound of the callback, in place; True while a blend goes on."""
        try:
            count = int(sound.shape[0])
            kept = int(self.__m_last.shape[0])
            if self.__m_left > 0:
                self.__m_left = self.__m_fader.m_blend_into(
                    self.__m_outgoing[kept - self.__m_left :], sound, sound, count
                )
            if count >= kept:
                self.__m_last[:] = sound[count - kept :]
            elif count > 0:
                self.__m_last[: kept - count] = self.__m_last[count:]
                self.__m_last[kept - count :] = sound
            return self.__m_left > 0
        except Exception:
            raise  # the callback counts it and plays silence
        finally:
            pass

    def m_break_off(self, sound: np.ndarray, played: int) -> bool:
        """Pass on sound that is silent from sample played on, because the queue ran empty."""
        try:
            self.m_play(sound[:played])
            np.copyto(self.__m_outgoing, self.__m_last[::-1])
            self.__m_start()
            return self.m_play(sound[played:])
        except Exception:
            raise
        finally:
            pass

    def m_begin(self) -> bool:
        """The next sound comes after silence: fade it in."""
        try:
            left = self.__m_left
            outgoing = self.__m_outgoing
            if left > 0:
                rest = outgoing[outgoing.shape[0] - left :]
                self.__m_fader.m_blend_into(rest, self.__m_silence, rest, left)
                outgoing[:left] = rest
            outgoing[left:] = DspConstants.ZERO
            return self.__m_start()
        except Exception:
            raise
        finally:
            pass

    def m_skip(self, ring: SpscRingBuffer, count: int) -> bool:
        """Leave count queued samples out and blend from the first of them into what follows."""
        try:
            ring.m_read_into(self.__m_outgoing)
            ring.m_skip(count - int(self.__m_outgoing.shape[0]))
            return self.__m_start()
        except Exception:
            raise
        finally:
            pass

    def __m_start(self) -> bool:
        """Begin a blend from the outgoing sound."""
        try:
            self.__m_left = int(self.__m_outgoing.shape[0])
            return self.__m_fader.m_start()
        except Exception:
            raise
        finally:
            pass
