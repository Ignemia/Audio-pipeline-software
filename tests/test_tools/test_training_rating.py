"""TrainingRating: opening, kinds of voice and size; every method uses one number."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_neat_trainer.utils import Formant_Activation_Auc
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Average_Voice, Rating_Measure


class TestTrainingRating:
    """The rule itself, its file, and the measurements."""

    @staticmethod
    def c_Facts(
        error: float = 0.05, kinds: tuple[Any, ...] = (0.9, 0.9, 0.9), quality: float = 0.5,
        **more: Any,
    ) -> dict[str, Any]:
        """The measurements of a network whose bands all have one quality."""
        try:
            return {"opening_error": error, "whisper_apart": 0.9, "singing_apart": 0.9,
                    "kinds": list(kinds), "placement": [quality] * 5, "width": [quality] * 5,
                    **more}
        except Exception:
            raise
        finally:
            pass

    def test_no_part_hides_another_and_bands_only_add(self) -> None:
        """Every part has its importance; bad bands cost nothing, good ones earn the reward."""
        try:
            rating, whole = TrainingRating(), 4.0 + 4.0 + 2.0 + 4.0
            base = rating.m_rate(self.c_Facts())
            better = rating.m_rate(self.c_Facts(error=0.01))
            assert better / base == pytest.approx((0.99 / 0.95) ** (4.0 / whole))
            wrong = rating.m_rate(self.c_Facts(kinds=(0.9, 0.9, 0.5)))
            assert wrong / base == pytest.approx((0.5 / 0.9) ** (4.0 / 3.0 / whole))
            lost = rating.m_rate(self.c_Facts(singing_apart=0.5))
            assert lost / base == pytest.approx((0.5 / 0.9) ** (2.0 / whole))
            assert rating.m_rate(self.c_Facts(kinds=(0.9, 0.9, None))) == pytest.approx(
                rating.s_Mean([(0.95, 4), (0.9, 4), (0.9, 2), (0.9, 8 / 3)])
            ), "what was not tested is left out"
            assert rating.m_rate(self.c_Facts(quality=0.1)) == base
            assert rating.m_rate(self.c_Facts(quality=1.0)) == pytest.approx(1.05 * base)
            assert base < rating.m_rate(self.c_Facts(quality=0.95)) < 1.05 * base
            assert rating.m_resonance(rating.AVERAGE_VOICE) == pytest.approx(0.5)
            rating.m_from_dict({"formant_weights": [1, 0, 0, 0, 0], "placement_share": 1.0})
            only_first = {"placement": [1.0, 0.1, 0.1, 0.1, 0.1], "width": [0.1] * 5}
            assert rating.m_resonance(only_first) == 1.0
            assert rating.m_rate({"speech": 0.9}) == 0.0, "measured before there were kinds"
        except Exception:
            raise
        finally:
            pass

    def test_file_limits_and_acceptance(self, tmp_path: Path) -> None:
        """Values survive saving and stay within limits; two tests alone decide."""
        try:
            rating = TrainingRating.s_Load(tmp_path)
            rating.m_from_dict({"speech_power": 99, "accept_noise": 0.2, "unknown": 1})
            assert rating.m_speech_power == 10.0 and rating.m_save(tmp_path)
            assert TrainingRating.s_Load(tmp_path).m_to_dict() == rating.m_to_dict()
            facts = self.c_Facts(0.024, (0.8, 0.81, 0.95), 0.1, noise=0.9, whisper=1.0,
                                 singing=1.0, neurons=500, links=9000)
            assert rating.m_problems(facts) == [], "nothing else can prevent it"
            assert rating.s_DescribeKinds(facts) == "speech 80%, whisper 81%, singing 95%"
            facts.update(opening_error=0.025, kinds=[0.9, 0.79, None])
            assert rating.m_problems(facts) == [
                "opening error 2.5 %, must be below 2.5 %", "whisper recognised 79%, must be 80%",
            ]
            assert rating.m_problems({"speech": 0.9}) == ["not measured"]
            assert rating.s_Opening(facts) == 0.975 and rating.s_Opening({}) == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_dropped_whispers_and_singing_cut_the_rating(self) -> None:
        """Free at first, then more and more, and nothing is left at what a network survives."""
        try:
            rating = TrainingRating()
            before = rating.m_rate(self.c_Facts())
            for name, cases in (
                ("whisper", ((0.0, 1.0), (0.02, 1.0), (0.1, 0.9), (0.5, 0.01), (1.0, 0.01))),
                ("singing", ((None, 1.0), (0.1, 1.0), (0.4, 0.01), (1.0, 0.01))),
            ):
                for dropped, left in cases:
                    found = rating.m_rate({**self.c_Facts(), name: dropped})
                    assert found == pytest.approx(left * before, abs=2e-3)
            cuts = [rating.m_whisper_cut(share / 50.0) for share in range(1, 51)]
            assert cuts == sorted(set(cuts)), "more dropped always costs more"
            rating.m_from_dict({"survive_whisper": 0.2, "free_whisper": 0.1})
            assert rating.m_whisper_cut(0.1) == 0.0
            assert rating.m_whisper_cut(0.2) == pytest.approx(1.0)
            rates = [rating.m_rate(self.c_Facts(whisper_apart=apart))
                     for apart in (None, 1.0, 0.9, 0.5)]  # guessing is worth nothing
            assert rates[0] > rates[2] and rates[1:] == sorted(rates[1:], reverse=True)
            assert rates[3] / rates[1] == pytest.approx(0.5 ** (4.0 / 14.0))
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
            facts = self.c_Facts()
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
        """Perfect answers have no error, unlabelled formants are skipped, fixed bands lose."""
        try:
            rng = np.random.default_rng(0)
            kinds = np.zeros((6, 80), dtype=np.int8)
            kinds[:4, 30:60] = np.array([[1], [2], [3], [1]])
            targets = rng.uniform(-0.5, 0.5, (6, 10))
            targets[3, 8:] = targets[1:3] = np.nan
            outputs = np.zeros((6, 80, N.OUTPUT_COUNT))
            outputs[:, :, N.OPEN] = np.where(kinds > 0, 0.8, -0.8)
            outputs[:, :, N.OPEN] += rng.uniform(-0.1, 0.1, (6, 80))
            for kind in range(1, N.BAND_FIRST):
                outputs[:, :, kind] = np.where(kinds == kind, 0.9, -0.9)
            outputs[:, :, N.BAND_FIRST :] = np.nan_to_num(targets)[:, None, :]
            facts = Rating_Measure(outputs, kinds, targets)
            assert facts["opening_error"] == facts["noise"] == facts["open_noise"] == 0.0
            assert facts["kinds"] == [1.0] * 3 and facts["open_singing"] == 1.0
            assert facts["whisper"] == facts["singing"] == 0.0
            assert facts["placement"] == [1.0] * 5 and facts["width"] == [1.0] * 5
            quiet = outputs.copy()
            quiet[1, 30:46, N.OPEN] = -0.95  # most of the whisper is not heard
            facts = Rating_Measure(quiet, kinds, targets)
            assert facts["whisper"] == 1.0
            assert facts["whisper_apart"] == pytest.approx(14.0 / 30.0, abs=1e-3)
            assert facts["opening_error"] == pytest.approx(16.0 / 90.0, abs=1e-3)
            assert Formant_Activation_Auc(quiet, kinds) == pytest.approx(
                1.0 - facts["opening_error"], abs=1e-3
            )
            always = np.full_like(outputs, 0.9)  # it drops nothing and still tells nothing apart
            facts = Rating_Measure(always, kinds, targets)
            assert facts["opening_error"] == 0.5 and facts["kinds"] == [0.5] * 3
            speech = (kinds == 1).astype(np.int8)  # nothing else to test
            facts = Rating_Measure(outputs, speech, targets)
            assert facts["kinds"] == [None] * 3 and facts["whisper"] is facts["singing"] is None
            floor = Rating_Average_Voice(rng.uniform(-0.5, 0.5, (6, 10)), kinds, targets)
            assert max(floor["placement"]) < 1.0 and floor["opening_error"] == 0.5
        except Exception:
            raise
        finally:
            pass

    def test_a_new_kind_is_asked_for_after_a_second(self) -> None:
        """Naming the kind before for a second is right; every longer wait costs."""
        try:
            kinds = np.zeros((1, 300), dtype=np.int8)
            kinds[0, 30:130], kinds[0, 130:230] = 1, 2
            for late, share in ((50, 1.0), (60, 0.9)):  # 10 of the 50 hops that count are wrong
                outputs = np.full((1, 300, N.OUTPUT_COUNT), -0.9)
                outputs[0, 30:230, N.OPEN] = 0.9
                outputs[0, 30 : 130 + late, 1] = outputs[0, 130 + late :, 2] = 0.9
                found = Rating_Measure(outputs, kinds, np.full((1, 10), np.nan))["kinds"]
                assert found == [pytest.approx(share), pytest.approx(share), None]
        except Exception:
            raise
        finally:
            pass
