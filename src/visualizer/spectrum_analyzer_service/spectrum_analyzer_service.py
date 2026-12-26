"""Turns the tapped audio into spectrum pictures."""

import time
from collections.abc import Callable

import numpy as np

from src.dsp_math import BlendedBandAnalyzer, DecayBallistics
from src.visualizer.i_spectrum_audio_reader import ISpectrumAudioReader
from src.visualizer.i_spectrum_source import ISpectrumSource
from src.visualizer.spectrum_constants import SpectrumConstants
from src.visualizer.spectrum_frame import SpectrumFrame


class SpectrumAnalyzerService(ISpectrumSource):
    """Analyses both sides of the equalizer. m_next_frame belongs to one thread at a time."""

    def __init__(
        self,
        tap: ISpectrumAudioReader,
        read_sample_rate: Callable[[], int],
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Bind the tap, the current sample rate and the clock."""
        try:
            self.__m_tap: ISpectrumAudioReader = tap
            self.__m_read_sample_rate: Callable[[], int] = read_sample_rate
            self.__m_clock: Callable[[], float] = clock
            self.__m_last_frame_s: float = clock()
            self.__m_last_audio_s: float | None = None
            self.__m_seen_drops: int = 0
            self.__m_collected: int = 0
            self.__m_sample_rate: int = 0
            self.__m_prepare(read_sample_rate())
        except Exception as exc:
            raise RuntimeError(f"Failed initializing SpectrumAnalyzerService: {exc}") from exc
        finally:
            pass

    def __m_prepare(self, sample_rate: int) -> bool:
        """Build everything that depends on the sample rate."""
        try:
            self.__m_analyzer: BlendedBandAnalyzer = BlendedBandAnalyzer(sample_rate)
            length = self.__m_analyzer.m_get_history_length()
            bands = self.__m_analyzer.m_get_centers_hz().shape[0]
            floor_db = BlendedBandAnalyzer.FLOOR_DB
            fall = SpectrumConstants.FALL_DB_PER_S
            self.__m_before: np.ndarray = np.zeros(length, dtype=np.float32)
            self.__m_after: np.ndarray = np.zeros(length, dtype=np.float32)
            self.__m_new_before: np.ndarray = np.zeros(length, dtype=np.float32)
            self.__m_new_after: np.ndarray = np.zeros(length, dtype=np.float32)
            self.__m_levels_db: np.ndarray = np.zeros(bands)
            self.__m_before_fall: DecayBallistics = DecayBallistics(bands, fall, floor_db)
            self.__m_after_fall: DecayBallistics = DecayBallistics(bands, fall, floor_db)
            self.__m_sample_rate = sample_rate
            return True
        except Exception as exc:
            raise RuntimeError(f"Spectrum analyzer cannot run at {sample_rate} Hz") from exc
        finally:
            pass

    def __m_clear_history(self) -> bool:
        """Empty both histories; nothing is measured until they are full again."""
        try:
            self.__m_before.fill(0.0)
            self.__m_after.fill(0.0)
            self.__m_collected = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_forget_audio(self) -> bool:
        """Drop the collected audio, so nothing old is analysed again."""
        try:
            self.__m_tap.m_flush()
            self.__m_seen_drops = self.__m_tap.m_get_dropped_blocks()
            return self.__m_clear_history()
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Start listening with an empty picture."""
        try:
            self.__m_forget_audio()
            self.__m_before_fall.m_reset()
            self.__m_after_fall.m_reset()
            self.__m_last_frame_s = self.__m_clock()
            self.__m_last_audio_s = None
            return self.__m_tap.m_arm(True)
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop listening."""
        try:
            return self.__m_tap.m_arm(False)
        except Exception:
            return False
        finally:
            pass

    def __m_collect(self) -> int:
        """Append the audio that arrived since the last picture; return its length (0 = none)."""
        try:
            if self.__m_tap.m_get_dropped_blocks() != self.__m_seen_drops:
                self.__m_forget_audio()
            self.__m_tap.m_skip_to_newest(self.__m_before.shape[0])
            count = self.__m_tap.m_read_into(self.__m_new_before, self.__m_new_after)
            if count == 0:
                return 0
            for history, arrived in (
                (self.__m_before, self.__m_new_before),
                (self.__m_after, self.__m_new_after),
            ):
                history[:-count] = history[count:]
                history[-count:] = arrived[:count]
            self.__m_collected = min(self.__m_collected + count, self.__m_before.shape[0])
            return count
        except Exception as exc:
            raise RuntimeError("Spectrum audio cannot be collected") from exc
        finally:
            pass

    def __m_is_active(self, now_s: float) -> bool:
        """Return True while equalizer audio keeps arriving; one block may last a second."""
        try:
            if self.__m_last_audio_s is None:
                return False
            block_s = self.__m_tap.m_get_block_length() / self.__m_sample_rate
            patience_s = max(
                SpectrumConstants.STALE_AFTER_S, SpectrumConstants.STALE_AFTER_BLOCKS * block_s
            )
            return now_s - self.__m_last_audio_s <= patience_s
        except Exception:
            return False
        finally:
            pass

    def __m_drop_stale_history(self, now_s: float) -> bool:
        """Forget the history once the audio stopped, so it cannot reappear when audio returns."""
        try:
            if self.__m_last_audio_s is None or self.__m_is_active(now_s):
                return False
            self.__m_clear_history()
            self.__m_last_audio_s = None
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_measure(
        self, history: np.ndarray, fall: DecayBallistics, ready: bool, elapsed_s: float
    ) -> np.ndarray:
        """Return the displayed levels of one side."""
        try:
            if not ready:
                self.__m_levels_db.fill(BlendedBandAnalyzer.FLOOR_DB)
            elif self.__m_analyzer.m_analyze_into(history, self.__m_levels_db) == 0:
                raise RuntimeError("Band levels cannot be computed")
            return fall.m_update(self.__m_levels_db, elapsed_s)
        except Exception as exc:
            raise RuntimeError("Spectrum side cannot be measured") from exc
        finally:
            pass

    def m_next_frame(self) -> SpectrumFrame | None:
        """Return the picture of this moment; raise when it cannot be computed."""
        try:
            now_s = self.__m_clock()
            elapsed_s = now_s - self.__m_last_frame_s
            self.__m_last_frame_s = now_s
            sample_rate = self.__m_read_sample_rate()
            if sample_rate != self.__m_sample_rate:
                self.__m_prepare(sample_rate)
                self.__m_forget_audio()
                self.__m_last_audio_s = None
            self.__m_drop_stale_history(now_s)
            if self.__m_collect() > 0:
                self.__m_last_audio_s = now_s
            active = self.__m_is_active(now_s)
            # The jump from the empty part of a history to the audio would show in every band.
            ready = active and self.__m_collected >= self.__m_before.shape[0]
            return SpectrumFrame(
                m_active=active,
                m_freqs_hz=self.__m_analyzer.m_get_centers_hz(),
                m_before_db=self.__m_measure(
                    self.__m_before, self.__m_before_fall, ready, elapsed_s
                ),
                m_after_db=self.__m_measure(self.__m_after, self.__m_after_fall, ready, elapsed_s),
            )
        except Exception as exc:
            raise RuntimeError(f"Spectrum picture failed: {exc}") from exc
        finally:
            pass
