"""TrainingRating: speech leads, resonance still counts, and every method uses one number."""

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Average_Voice, Rating_Measure


class TestTrainingRating:
    """The rule itself, its file, and the measurements."""

    def test_speech_leads_but_cannot_hide_bad_bands(self) -> None:
        """One point of speech is worth about four of resonance; bad bands always cost."""
        try:
            rating = TrainingRating()

            def Facts(speech: float, quality: float) -> dict:
                """A network whose bands all have one quality."""
                return {"speech": speech, "placement": [quality] * 5, "width": [quality] * 5}

            assert rating.m_resonance(rating.AVERAGE_VOICE) == pytest.approx(0.5)
            assert rating.m_resonance(Facts(1.0, 1.0)) == 1.0
            base = rating.m_rate(Facts(0.9, 0.9))
            assert rating.m_rate(Facts(0.99, 0.9)) / base == pytest.approx(1.1**0.8)
            assert rating.m_rate(Facts(1.0, 0.3)) < rating.m_rate(Facts(0.85, 0.9))
            rating.m_from_dict({"formant_weights": [1, 0, 0, 0, 0], "placement_share": 1.0})
            only_first = {"placement": [1.0, 0.1, 0.1, 0.1, 0.1], "width": [0.1] * 5}
            assert rating.m_resonance(only_first) == 1.0
        except Exception:
            raise
        finally:
            pass

    def test_file_limits_and_acceptance(self, tmp_path: Path) -> None:
        """Values survive saving, stay within limits; acceptance names each failed limit."""
        try:
            rating = TrainingRating.s_Load(tmp_path)
            rating.m_from_dict({"speech_power": 99, "accept_noise": 0.2, "unknown": 1})
            assert rating.m_speech_power == 10.0 and rating.m_save(tmp_path)
            assert TrainingRating.s_Load(tmp_path).m_to_dict() == rating.m_to_dict()
            facts: dict[str, Any] = {
                "speech": 0.95, "noise": 0.3, "placement": [0.5] * 5, "width": [0.5] * 5,
            }
            assert len(rating.m_problems(facts)) == 3, "whispers were not measured"
            facts.update(noise=0.1, placement=[0.95] * 5, width=[0.95] * 5)
            facts["whisper"] = None
            assert rating.m_problems(facts) == [], "nothing to test"
            assert (rating.m_survive_whisper, rating.m_accept_whisper) == (0.5, 0.02)
            before = rating.m_rate(facts)
            for dropped, left in ((0.0, 1.0), (0.02, 1.0), (0.1, 0.9), (0.5, 0.01), (1.0, 0.01)):
                facts["whisper"] = dropped
                assert rating.m_rate(facts) == pytest.approx(left * before, abs=2e-3)
            cuts = [rating.m_whisper_cut(share / 50.0) for share in range(1, 51)]
            assert cuts == sorted(set(cuts)), "more dropped always costs more"
            rating.m_from_dict({"survive_whisper": 0.2, "accept_whisper": 0.1})
            assert rating.m_whisper_cut(0.1) == 0.0
            assert rating.m_whisper_cut(0.2) == pytest.approx(1.0)
            rating.m_from_dict({"accept_whisper": 0.02})
            facts["whisper"] = 0.25
            assert rating.m_problems(facts) == ["whispers dropped 25% > 2%"]
        except Exception:
            raise
        finally:
            pass

    def test_size(self) -> None:
        """Wanted sizes are free, small ones cost a little, large ones by the square."""
        try:
            rating = TrainingRating()
            for size in ((8, 50), (50, 2000), (30, 700), (None, None)):
                assert rating.m_size_cut(*size) == 0.0
            assert rating.m_size_cut(0, 0) == pytest.approx(0.1), "slightly"
            assert rating.m_size_cut(75, 700) == pytest.approx(0.125)
            assert rating.m_size_cut(30, 4000) == pytest.approx(0.5)
            assert rating.m_size_cut(100, 4000) == pytest.approx(1.0)
            facts: dict[str, Any] = {
                "speech": 0.95, "placement": [0.9] * 5, "width": [0.9] * 5, "whisper": 0.0,
            }
            before = rating.m_rate(facts)
            assert rating.m_rate({**facts, "neurons": 75, "links": 700}) == pytest.approx(
                0.875 * before
            )
            left = rating.m_rate({**facts, "neurons": 500, "links": 9000})
            assert left == pytest.approx(rating.LEAST_LEFT * before)
        except Exception:
            raise
        finally:
            pass

    def test_measurements(self) -> None:
        """Perfect outputs score 1, unlabelled formants are skipped, fixed bands score less."""
        try:
            rng = np.random.default_rng(0)
            labels = np.zeros((6, 80), dtype=bool)
            labels[:3, 30:60] = True
            targets = rng.uniform(-0.5, 0.5, (6, 10))
            targets[1, 8:] = np.nan
            outputs = np.zeros((6, 80, 11))
            outputs[:, :, 0] = np.where(labels, 0.9, -0.9)
            outputs[:, :, 1:] = np.nan_to_num(targets)[:, None, :]
            facts = Rating_Measure(outputs, labels, targets)
            assert facts["speech"] == 1.0 and facts["noise"] == 0.0
            assert facts["placement"] == [1.0] * 5 and facts["width"] == [1.0] * 5
            assert facts["whisper"] is None
            targets[:2] = np.nan  # two whispered scenes; most of one whisper is not heard
            outputs[0, 30:46, 0] = -0.9
            assert Rating_Measure(outputs, labels, targets)["whisper"] == 0.5
            outputs[0, 30:46, 0], targets[:2] = 0.9, 0.1
            floor = Rating_Average_Voice(targets, labels, targets)
            assert max(floor["placement"]) < 1.0 and floor["speech"] == pytest.approx(0.5)
        except Exception:
            raise
        finally:
            pass
