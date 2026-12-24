"""Large networks train in smaller groups, and every network learns the same."""

from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

from tests.test_tools.test_population_evaluator import (  # noqa: E402
    TestPopulationEvaluator as Networks,
)
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K  # noqa: E402
from tools.vad_training.network_groups import NetworkGroups  # noqa: E402

STEP: tuple[int, int] = (4, 6)


class TestNetworkGroups:
    """Groups keep their size while they fit."""

    def test_segments_change_memory_not_results(self, tmp_path: Path) -> None:
        """Answers and gradients are those of a step that keeps everything."""
        try:
            family = Networks.c_Genomes(tmp_path, 6, 0.3)
            groups = NetworkGroups(torch, K.BAND_COUNT, "cpu")
            sound = torch.randn(*STEP, K.BAND_COUNT)
            found = []
            for megabytes in (10_000.0, 1e-9):
                made = list(groups.m_groups(family, 4, STEP, megabytes))
                assert [network.m_get_count() for network in made] == [4, 2]
                answers = made[0].m_forward(sound)
                answers.square().mean().backward()
                found.append([answers.detach(), *(v.grad for v in made[0].m_get_parameters())])
            for whole, cut in zip(*found, strict=True):
                torch.testing.assert_close(cut, whole)
        except Exception:
            raise
        finally:
            pass
