"""FormantDetector: hop timing, output limits, block-size independence (FP1-I-11)."""

from pathlib import Path

import numpy as np

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantDecision, FormantDetector, FormantVadConstants
from tests.support.formant_model_factory import FormantModelFactory

RATE = 48000
HOP = 960  # 20 ms at 48 kHz


class TestFormantDetector:
    """From 48 kHz audio to one decision per 20 ms."""

    def __m_detector(self, folder: Path, rate: int = RATE) -> FormantDetector:
        """Load the hand-made model."""
        try:
            detector = FormantDetector()
            assert detector.m_configure(rate)
            assert detector.m_load(FormantModelFactory.s_Write(folder / "model.json")).m_is_ok()
            return detector
        except Exception:
            raise
        finally:
            pass

    def __m_probabilities(
        self, detector: FormantDetector, audio: np.ndarray, block: int
    ) -> np.ndarray:
        """Return the activation of every hop."""
        try:
            values = []
            for start in range(0, audio.shape[0], block):
                part = audio[start : start + block]
                for hop in range(detector.m_run(part, part.shape[0])):
                    values.append(detector.m_get_decision(hop).m_open_probability)
            return np.array(values)
        except Exception:
            raise
        finally:
            pass

    def test_outputs_stay_inside_limits(self) -> None:
        """Any network output gives a probability and bands inside the limits, inside the edge."""
        try:
            decision = FormantDecision()
            rng = np.random.default_rng(0)
            count = FormantVadConstants.OUTPUT_COUNT
            extremes = [np.full(count, -5.0), np.full(count, 5.0)]
            for raw in [*extremes, *rng.uniform(-1.0, 1.0, (200, count))]:
                assert decision.m_update(raw)
                assert 0.0 <= decision.m_open_probability <= 1.0
                kinds = decision.m_kind_probabilities
                assert kinds.shape == (3,) and 0.0 <= kinds.min() <= kinds.max() <= 1.0
                for formant in range(FormantVadConstants.FORMANT_COUNT):
                    low, high = FormantVadConstants.BASE_LIMITS_HZ[formant]
                    base, width = decision.m_base_hz[formant], decision.m_range_hz[formant]
                    assert low - 1e-6 <= base <= high + 1e-6
                    assert 0.0 < width <= FormantVadConstants.RANGE_LIMITS_HZ[formant][1] + 1e-6
                    assert base + width <= FormantVadConstants.MAX_EDGE_HZ + 1e-6
            before = decision.m_open_probability
            assert not decision.m_update(np.full(count, np.nan))
            assert decision.m_open_probability == before
            raw = np.zeros(count)
            raw[FormantVadConstants.OPEN + int(VoiceKind.WHISPER)] = 0.5
            assert decision.m_update(raw) and decision.m_open_probability == 0.5
            assert int(decision.m_kind_probabilities.argmax()) + 1 == VoiceKind.WHISPER
            assert decision.m_close() and decision.m_open_probability == 0.0
            assert not decision.m_kind_probabilities.any()
        except Exception:
            raise
        finally:
            pass

    def test_one_decision_per_hop_and_loud_sound_activates(self, tmp_path: Path) -> None:
        """Three seconds give 150 hops; a loud passage raises the activation."""
        try:
            rng = np.random.default_rng(1)
            audio = (1e-3 * rng.standard_normal(3 * RATE)).astype(np.float32)
            audio[2 * RATE : 2 * RATE + RATE // 2] *= 100.0
            values = self.__m_probabilities(self.__m_detector(tmp_path), audio, 512)
            assert abs(values.shape[0] - 150) <= 1
            assert values[50:98].max() < 0.5 < values[104:122].min()
        except Exception:
            raise
        finally:
            pass

    def test_block_size_does_not_matter(self, tmp_path: Path) -> None:
        """Every engine block size gives the same decisions."""
        try:
            rng = np.random.default_rng(2)
            audio = (0.05 * rng.standard_normal(RATE)).astype(np.float32)
            reference = self.__m_probabilities(self.__m_detector(tmp_path), audio, 512)
            for block in (64, 777, 8192):
                other = self.__m_probabilities(self.__m_detector(tmp_path), audio, block)
                assert np.allclose(other, reference, atol=1e-5), block
        except Exception:
            raise
        finally:
            pass

    def test_silence_nan_and_missing_model_never_activate(self, tmp_path: Path) -> None:
        """No model gives no hops; unusable audio keeps the activation at zero, then recovers."""
        try:
            silent = np.zeros(4 * HOP, dtype=np.float32)
            assert FormantDetector().m_run(silent, silent.shape[0]) == 0
            detector = self.__m_detector(tmp_path)
            assert self.__m_probabilities(detector, silent, HOP).max() < 0.5
            broken = np.full(4 * HOP, np.nan, dtype=np.float32)
            assert self.__m_probabilities(detector, broken, HOP).max() < 0.5
            rng = np.random.default_rng(3)
            noise = (1e-3 * rng.standard_normal(RATE)).astype(np.float32)
            noise[RATE // 2 :] *= 100.0
            assert self.__m_probabilities(detector, noise, HOP)[-10:].min() > 0.5
        except Exception:
            raise
        finally:
            pass
