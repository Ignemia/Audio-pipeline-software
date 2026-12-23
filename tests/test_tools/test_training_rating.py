"""TrainingRating: speech leads, resonance still counts, and every method uses one number."""

import json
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
            facts["whisper"], rates = 0.0, []
            for apart in (None, 1.0, 0.9, 0.5):  # guessing is worth nothing
                facts["whisper_apart"] = apart
                rates.append(rating.m_rate(facts))
            assert rates[0] > rates[2] and rates[1:] == sorted(rates[1:], reverse=True)
            assert rates[3] / rates[1] == pytest.approx(0.5 ** (4.0 / 15.0))
        except Exception:
            raise
        finally:
            pass

    def test_size(self) -> None:
        """Goldilocks is free, acceptable costs a little, outside costs steeply."""
        try:
            rating = TrainingRating()
            for size in ((12, 32), (32, 256), (20, 100), (None, None)):
                assert rating.m_size_cut(*size) == 0.0
            for neurons, cut in ((8, 0.05), (10, 0.025), (48, 0.025), (64, 0.05)):
                assert rating.m_size_cut(neurons, None) == pytest.approx(cut)
            for links, cut in ((24, 0.05), (28, 0.025), (512, 0.025), (768, 0.05)):
                assert rating.m_size_cut(None, links) == pytest.approx(cut)
            assert rating.m_size_cut(64, 768) == pytest.approx(0.1), "both measures add up"
            assert rating.m_size_cut(96, None) == pytest.approx(1.05), "half again as large"
            assert rating.m_size_cut(None, 1152) == pytest.approx(1.05)
            assert rating.m_size_cut(4, None) == pytest.approx(1.05)
            assert rating.m_size_cut(None, 0) == pytest.approx(2.05)
        except Exception:
            raise
        finally:
            pass

    def test_size_is_continuous_and_never_flat(self) -> None:
        """No jump at any edge; further from goldilocks always costs more, without end."""
        try:
            rating = TrainingRating()
            for edge in (8, 12, 32, 64):
                near = [rating.m_size_cut(edge + step, None) for step in (-1e-6, 0.0, 1e-6)]
                assert max(near) - min(near) < 1e-5
            upward = [rating.m_size_cut(None, links) for links in range(256, 8001, 16)]
            assert upward == sorted(set(upward))
            downward = [rating.m_size_cut(neurons, None) for neurons in range(12, -1, -1)]
            assert downward == sorted(set(downward))
            facts: dict[str, Any] = {
                "speech": 0.95, "placement": [0.9] * 5, "width": [0.9] * 5, "whisper": 0.0,
            }
            before = rating.m_rate(facts)
            assert rating.m_rate({**facts, "neurons": 20, "links": 512}) == pytest.approx(
                0.975 * before
            )
            left = rating.m_rate({**facts, "neurons": 500, "links": 9000})
            assert left == pytest.approx(rating.LEAST_LEFT * before)
        except Exception:
            raise
        finally:
            pass

    def test_size_edges_and_earlier_files(self, tmp_path: Path) -> None:
        """Edges entered the wrong way round are ordered; old size names are ignored."""
        try:
            rating = TrainingRating()
            rating.m_from_dict({
                "neurons_goldilocks_min": 40, "neurons_goldilocks_max": 10,
                "links_acceptable_min": 900, "links_acceptable_max": 16,
                "steep_penalty": 0,
            })
            values = rating.m_to_dict()
            for measure in ("neurons", "links"):
                edges = [values[f"{measure}_{edge}"] for edge in rating.ZONE_EDGES]
                assert edges == sorted(edges)
            assert rating.m_steep_penalty == 0.1
            old = {
                "speech_power": 4.5, "neurons_low": 1.0, "neurons_high": 100.0,
                "links_low": 50.0, "links_high": 2500.0, "large_penalty": 0.5,
            }
            (tmp_path / TrainingRating.FILE).write_text(json.dumps(old), encoding="utf-8")
            loaded = TrainingRating.s_Load(tmp_path)
            assert loaded.m_speech_power == 4.5
            assert loaded.m_to_dict() == {**TrainingRating().m_to_dict(), "speech_power": 4.5}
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
            assert facts["whisper"] is None and facts["whisper_apart"] is None
            targets[:2] = np.nan  # two whispered scenes; most of one whisper is not heard
            outputs[0, 30:46, 0] = -0.9
            facts = Rating_Measure(outputs, labels, targets)
            assert facts["whisper"] == 0.5 and 0.5 < facts["whisper_apart"] < 1.0
            always = np.full_like(outputs, 0.9)  # it drops nothing and still tells nothing apart
            assert Rating_Measure(always, labels, targets)["whisper_apart"] == 0.5
            outputs[0, 30:46, 0], targets[:2] = 0.9, 0.1
            floor = Rating_Average_Voice(targets, labels, targets)
            assert max(floor["placement"]) < 1.0 and floor["speech"] == pytest.approx(0.5)
        except Exception:
            raise
        finally:
            pass
