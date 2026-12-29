"""XRT-07: a hop of the echo canceller works in prepared arrays, its transforms too."""

from collections.abc import Callable

import numpy as np
import pytest

from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.aec_settings import AecSettings
from src.dsp_nodes.aec.closed_loop_howl_suppressor import ClosedLoopHowlSuppressor
from src.dsp_nodes.aec.double_talk_detector import DoubleTalkDetector
from src.dsp_nodes.aec.late_reverb_suppressor import LateReverbSuppressor
from src.dsp_nodes.aec.pbfdaf_echo_canceller import PbfdafEchoCanceller
from src.dsp_nodes.aec.residual_echo_suppressor import ResidualEchoSuppressor
from tests.support.allocation_meter import AllocationMeter
from tests.support.array_memory_counter import ArrayMemoryCounter

RATE = 48000
BINS = AecConstants.POST_BINS
HOP = AecConstants.PBFDAF_BLOCK_SIZE
GAIN_FLOOR = 0.05
SPECTRUM_BYTES = BINS * np.dtype(np.float32).itemsize
HISTORY_BYTES = (
    AecConstants.DEFAULT_PARTITIONS * AecConstants.PBFDAF_BINS * np.dtype(np.complex64).itemsize
)
WARM_HOPS = 40


class TestAecAllocation:
    """Every part after warm-up, with sound that takes its longest path."""

    @staticmethod
    def c_Howl(spectrum: np.ndarray, gain: np.ndarray) -> Callable[[], object]:
        """The search for howling, with a tone that lasts long enough to be lowered."""
        try:
            howl = ClosedLoopHowlSuppressor()
            return lambda: howl.m_compute_gain(spectrum, True, False, GAIN_FLOOR, gain)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Reverb(spectrum: np.ndarray, gain: np.ndarray) -> Callable[[], object]:
        """The late reverberation with its noise tracker."""
        try:
            reverb = LateReverbSuppressor(RATE)
            assert reverb.m_configure(RATE, AecSettings(m_dereverb_enabled=True))
            return lambda: reverb.m_compute_gain(spectrum, GAIN_FLOOR, gain)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Residual(spectrum: np.ndarray, gain: np.ndarray) -> Callable[[], object]:
        """The leftover echo, estimated from echo and speaker."""
        try:
            residual = ResidualEchoSuppressor()

            def run_hop() -> bool:
                """Follow the spectra, then compute the gain."""
                residual.m_track_spectra(spectrum, spectrum, spectrum)
                return residual.m_compute_gain(
                    spectrum, 1.0, 1.0, True, False, 0.0, GAIN_FLOOR, gain
                )

            return run_hop
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("part", ["c_Howl", "c_Reverb", "c_Residual"])
    def test_a_gain_is_computed_without_an_array_per_step(self, part: str) -> None:
        """One copy of the spectrum would show; every step used to make some."""
        try:
            spectrum = np.random.default_rng(4).exponential(1e-3, BINS).astype(np.float32)
            spectrum[100] = 50.0
            gain = np.ones(BINS, dtype=np.float32)
            run_hop = getattr(self, part)(spectrum, gain)
            level = spectrum.copy()
            lowest = 1.0
            for hop in range(WARM_HOPS):  # louder and quieter: the late tail needs a change
                np.multiply(level, 1.0 if hop % 8 < 2 else 0.01, out=spectrum)
                run_hop()
                lowest = min(lowest, float(gain.min()))
            assert lowest < 1.0
            np.copyto(spectrum, level)
            taken = ArrayMemoryCounter.s_BytesTaken(run_hop)
            assert taken < SPECTRUM_BYTES, taken
            with_a_copy = ArrayMemoryCounter.s_BytesTaken(lambda: (run_hop(), spectrum.copy()))
            assert with_a_copy == taken + SPECTRUM_BYTES
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("step_size", [0.0, 0.5])
    def test_a_hop_makes_no_copy_of_the_reference_history(self, step_size: float) -> None:
        """With and without learning a hop holds far less than one history."""
        try:
            canceller = PbfdafEchoCanceller(sample_rate=RATE)
            detector = DoubleTalkDetector()
            assert canceller.m_get_partitions() == AecConstants.DEFAULT_PARTITIONS
            sound = np.random.default_rng(5).normal(0.0, 0.1, HOP).astype(np.float32)
            error, echo = np.zeros(HOP, dtype=np.float32), np.zeros(HOP, dtype=np.float32)

            def run_hop() -> float:
                """One hop with speaker sound."""
                return canceller.m_process_hop(
                    sound, sound, step_size, True, error, echo, detector, True
                )

            for _ in range(WARM_HOPS):
                run_hop()
            peak = AllocationMeter.s_PeakBytes(run_hop, repeats=3)
            assert peak < HISTORY_BYTES // 4, peak
        except Exception:
            raise
        finally:
            pass

    def test_a_new_tail_length_keeps_the_newest_reference(self) -> None:
        """The history stands twice; both copies must follow a change of the length."""
        try:
            rng = np.random.default_rng(6)
            speaker = rng.normal(0.0, 0.1, 900 * HOP).astype(np.float32)
            microphone = 0.5 * np.concatenate([np.zeros(40, np.float32), speaker[:-40]])
            canceller = PbfdafEchoCanceller(sample_rate=RATE, tail_ms=64.0)
            detector = DoubleTalkDetector()
            error, echo = np.zeros(HOP, dtype=np.float32), np.zeros(HOP, dtype=np.float32)
            left_over: list[float] = []
            for start in range(0, speaker.shape[0], HOP):
                if start == 800 * HOP:
                    assert canceller.m_configure(RATE, 128.0)
                part = slice(start, start + HOP)
                canceller.m_process_hop(
                    microphone[part], speaker[part], 0.5, True, error, echo, detector, True
                )
                left_over.append(float(np.sqrt(np.mean(np.square(error)))))
            before, after = max(left_over[780:800]), max(left_over[800:820])
            assert before < 0.02 and after < 1.5 * before, (before, after)
        except Exception:
            raise
        finally:
            pass
