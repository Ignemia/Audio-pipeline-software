"""Every number of a method is in one group, so none gets lost."""

import pytest

from tools.vad_training.general_page import GeneralPage
from tools.vad_training.method_groups import MethodGroups
from tools.vad_training.training_settings import TrainingSettings


class TestMethodGroups:
    """Only names, no window."""

    ELSEWHERE: frozenset[str] = frozenset(  # sliders, and what holds per stage
        {"simpler", "larger", *GeneralPage.NOT_SHOWN})

    @pytest.mark.parametrize("kind", ["neat", "hybrid", "gru"])
    def test_every_number_once(self, kind: str) -> None:
        """A new number of a method must get a group."""
        try:
            names = [spec[0] for spec in TrainingSettings.SPECS[kind]]
            members = [name for groups in MethodGroups.GROUPS[kind].values()
                       for _, group in groups for name in group if name != MethodGroups.START]
            assert len(members) == len(set(members)) and set(members) <= set(names)
            forgotten = set(names) - set(members) - self.ELSEWHERE
            assert forgotten <= {"generations"}, "it would be listed under More"
            shown = [title for title, _ in MethodGroups.s_Sort(
                kind, MethodGroups.TRAINING, [*names, "unknown"])]
            assert shown[-1] == MethodGroups.OTHER, "nothing disappears"
        except Exception:
            raise
        finally:
            pass

    def test_a_number_is_found_by_its_group(self) -> None:
        """What the user looked for: the connections of a new neuron."""
        try:
            for kind in ("neat", "hybrid"):
                groups = dict(MethodGroups.s_Sort(kind, MethodGroups.BUILDING, [
                    "new_links", "add_neuron", "elites"]))
                assert groups == {"New neurons": ["add_neuron", "new_links"]}
            assert MethodGroups.s_Short("Stuck after generations") == "After generations"
            assert MethodGroups.s_Short("Grow: most units") == "Most units"
        except Exception:
            raise
        finally:
            pass
