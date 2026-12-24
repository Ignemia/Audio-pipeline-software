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

    def test_split_only_when_needed(self, tmp_path: Path) -> None:
        """The answers of a network do not depend on its group."""
        try:
            family = Networks.c_Genomes(tmp_path, 6, 0.3)
            groups = NetworkGroups(torch, K.BAND_COUNT, "cpu")
            whole = list(groups.m_groups(family, 6, STEP, 10_000.0))
            assert [network.m_get_count() for network in whole] == [6]
            needed = whole[0].m_get_memory(*STEP) / NetworkGroups.MEGABYTE
            split = list(groups.m_groups(family, 6, STEP, needed / 2.5))
            assert [network.m_get_count() for network in split] == [2, 2, 2]
            alone = list(groups.m_groups(family[:2], 6, STEP, 1e-9))
            assert [network.m_get_count() for network in alone] == [1, 1], "one always trains"
            sound = torch.randn(*STEP, K.BAND_COUNT)
            with torch.no_grad():
                together = whole[0].m_forward(sound)
                apart = torch.cat([network.m_forward(sound) for network in split])
            torch.testing.assert_close(apart, together)
        except Exception:
            raise
        finally:
            pass
