"""The new networks of NEAT: random ones between two sizes, and designs with their share."""

import random
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.answer_wiring import AnswerWiring
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.first_population import FirstPopulation as First
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_design import PopulationDesign as Design
from tools.vad_training.population_history import PopulationHistory
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_program import TrainingProgram


class TestFirstPopulation:
    """48 inputs, as for one lookback time."""

    INPUTS: list[int] = [-key for key in range(1, 49)]

    def m_check(self, neurons: list[int], links: list[tuple[int, int]]) -> bool:
        """Every neuron hears something and is heard, and nothing goes back."""
        try:
            heard, told = {target for _, target in links}, {source for source, _ in links}
            order = {key: place for place, key in enumerate(neurons)}
            assert set(neurons) <= heard & told and N.OPEN in heard
            assert len(set(links)) == len(links)
            assert all(order[source] < order[target] for source, target in links
                       if source in order and target in order)
            return True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("text", "links", "made"), [
        ("I-3-4-7-2-o", 128, 128), ("3-4-7-2", 23, 23), ("I-5-O", 400, 293), ("2-2", 104, 104),
    ])
    def test_design(self, text: str, links: int, made: int) -> None:
        """The layers and links asked for; with no place for more there are fewer."""
        try:
            design = Design(Design.s_Layers(text), links, 100.0)
            first = First(m_designs=(design,))
            for seed in range(5):
                random.seed(seed)
                neurons, wired = first.m_wire(
                    self.INPUTS, list(range(14, 14 + first.m_most())), [])
                assert self.m_check(neurons, wired)
                assert len(neurons) == sum(design.m_layers) and len(wired) == made
            if text.startswith("I-3"):
                assert design.m_name() == "I-3-4-7-2-O" and design.m_layers == (3, 4, 7, 2)
        except Exception:
            raise
        finally:
            pass

    def test_shares(self) -> None:
        """Every design has its part of the population, the rest is random between the limits."""
        try:
            random.seed(1)
            first = First(m_designs=(Design((20,), 200, 5.0), Design((3, 13, 2), 90, 30.0)))
            assert first.m_rest() == 65.0 and first.m_most() == 20
            counted: list[int] = []
            made = [first.m_wire(self.INPUTS, list(range(14, 34)), counted) for _ in range(400)]
            sizes = [(len(neurons), len(links)) for neurons, links in made]
            assert counted == [20, 120, 260], "exactly, not by chance"
            assert sizes.count((20, 200)) == 20 and sizes.count((18, 90)) == 120
            assert sizes[:100].count((18, 90)) == 30, "well mixed: any part has the same shares"
            rest = [size for size in sizes if size not in ((20, 200), (18, 90))]
            assert {neurons for neurons, _ in rest} == set(range(5, 13))
            assert min(links for _, links in rest) in range(64, 72)
            assert max(links for _, links in rest) in range(120, 129)
            assert all(self.m_check(*one) for one in made)
        except Exception:
            raise
        finally:
            pass

    def test_refuses(self) -> None:
        """What cannot be wired is told; a damaged file means the standard."""
        try:
            for layers, links, share, words in (
                ((3, 0), 50, 5.0, "needs a neuron"), ((3, 4, 7, 2), 10, 5.0, "needs 23 to"),
                ((3,), 50, 101.0, "from 0 to 100"),
            ):
                with pytest.raises(ValueError, match=words):
                    Design(layers, links, share)
            with pytest.raises(ValueError, match="no shape"):
                Design.s_Layers("I-three-O")
            with pytest.raises(ValueError, match="the least first"):
                First(m_neurons_least=13)
            with pytest.raises(ValueError, match="at most 8,000"):
                First(m_links_most=9000)
            with pytest.raises(ValueError, match="more than the whole"):
                First(m_designs=(Design(m_share=60.0), Design(m_share=50.0)))
            first = First(2, 3, 40, 50, (Design((2, 3), 40, 12.0),))
            assert First.s_FromDict(first.m_to_dict()) == first
            assert First.s_FromDict({"designs": [{}]}) == First() == First.s_FromDict(None)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("seed", range(4))
    def test_new_neurons_have_new_numbers(self, tmp_path: Path, seed: int) -> None:
        """From the first child on: no number that another network has, or breeding ends."""
        try:
            neat = pytest.importorskip("neat")
            from tools.vad_training.new_population import NewPopulation

            random.seed(seed)
            NetworkShape.s_Use((50.0,), single=True)
            First(1, 6, 12, 100, (Design((3, 4, 3), 64, 20.0), Design((7, 4), 40, 20.0))).m_store(
                tmp_path)
            living = NewPopulation.s_Make(neat, tmp_path, 120)
            shared = set(range(N.OUTPUT_COUNT, N.OUTPUT_COUNT + 11))
            assert living.config.genome_config.get_new_node_key({}) == max(shared) + 1
            for generation in range(5):
                for member in living.population.values():
                    member.fitness = -random.random()
                before = {key for one in living.population.values() for key in one.nodes}
                living.population = living.reproduction.reproduce(
                    living.config, living.species, 120, generation)
                living.species.speciate(living.config, living.population, generation)
                made = {key for one in living.population.values() for key in one.nodes} - before
                assert not made or min(made) > max(shared), "a new neuron took an old number"
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    def test_no_network_loses_everything(self, tmp_path: Path) -> None:
        """Networks of one neuron, and mutations that remove as often as they can."""
        try:
            neat = pytest.importorskip("neat")
            from tools.vad_training.new_population import NewPopulation

            random.seed(3)
            NetworkShape.s_Use((), single=True)
            First(1, 2, 4, 12).m_store(tmp_path)
            living = NewPopulation.s_Make(neat, tmp_path, 80)
            genes = living.config.genome_config
            genes.node_delete_prob = genes.conn_delete_prob = 1.0
            genes.node_add_prob = genes.conn_add_prob = 0.0
            for generation in range(8):
                for member in living.population.values():
                    member.fitness = -random.random()
                living.population = living.reproduction.reproduce(
                    living.config, living.species, 80, generation)
                living.species.speciate(living.config, living.population, generation)
                assert all(one.connections and len(one.nodes) > N.OUTPUT_COUNT
                           for one in living.population.values())
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    def test_a_training_begins_with_them(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Its first generation; in the next round the random networks beside the best ones."""
        try:
            pytest.importorskip("neat")
            special = Rounds.c_Quick(tmp_path, monkeypatch)
            settings = StudioSettings(special.m_root)
            first = First(5, 5, 70, 70, (Design((3, 4, 7, 2), 128, 25.0),))
            assert settings.m_set(StudioSettings.FIRST, first.m_to_dict())
            assert settings.m_set(StudioSettings.NORMAL, False)
            monkeypatch.setattr(  # trait neurons would change the counted links
                AnswerWiring, "s_Prepare", staticmethod(lambda *_: 0.0))
            step = ProgramStep(M.NEAT, 0.1)
            root = special.m_plan(TrainingProgram("real").m_add({"singing": step}))
            for turn in (1, 2):
                home = StepFolder.s_Of(root, "singing", 1, turn)
                home.m_order(step)
                assert SpecialistRound.s_Work(home.m_path, tmp_path) == 0
                history = PopulationHistory(home.m_path)
                history.m_update()
                rows = history.m_rows
                begin = rows["generation"] == 0
                sizes = Counter(zip(rows["neurons"][begin].tolist(),
                                    rows["links"][begin].tolist(), strict=True))
                if turn == 1:
                    assert sizes == {(16, 128): 15, (5, 70): 45}, "of 60"
                else:
                    assert sizes[16, 128] >= 5 and sizes[5, 70] >= 15
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    def test_in_the_window(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Add, change, share out and remove designs; many of them take several pages."""
        try:
            runs = Studio.c_Runs(tmp_path)

            def Visit(app: Any, page: Any) -> None:
                """Use the tab with the new networks."""
                assert page.m_show_tab(page.FIRST)
                panel = page.m_first

                def Known() -> First:
                    """Return what is stored."""
                    return StudioSettings(runs / "specialists").m_first()

                assert panel.m_type("neurons_most", "20") == "" and Known().m_neurons_most == 20
                assert "least first" in panel.m_type("neurons_least", "30")
                assert panel.m_new() and panel.m_new() and Known().m_rest() == 90.0
                row = panel.m_rows[0]
                assert row.m_set("layers", "I-6-5-O") and panel.m_rows[0].m_set("links", "90")
                assert not panel.m_rows[0].m_set("links", "3")
                assert "needs 17" in panel.m_problem.cget("text")
                assert panel.m_rows[0].m_fields["links"].get() == "90"
                sliders = panel.m_sliders
                assert sliders.m_slide("0", 40.0) and sliders.m_release()
                assert [one.m_share for one in Known().m_designs] == [40.0, 5.0]
                assert Known().m_rest() == 55.0 and sliders.m_values[panel.REST] == 55.0
                assert panel.m_sliders.m_slide("0", 99.0) and panel.m_sliders.m_release()
                assert [one.m_share for one in Known().m_designs] == [95.0, 5.0], "no more left"
                assert panel.m_sliders.m_slide(panel.REST, 55.0) and panel.m_sliders.m_release()
                assert Known().m_rest() == 55.0
                assert panel.m_sliders.m_slide("0", 40.0) and panel.m_sliders.m_release()
                other = Known().m_designs[1].m_share
                assert panel.m_sliders.m_lock("0") and panel.m_sliders.m_slide("1", 5.0)
                assert panel.m_sliders.m_release() and other <= 5.0
                for _ in range(panel.PER_PAGE - 1):
                    assert panel.m_new()
                assert len(panel.m_rows) == 1 and panel.m_back.winfo_manager()
                assert panel.m_turn(-1) and len(panel.m_rows) == panel.PER_PAGE
                assert panel.m_remove(0) and Known().m_designs[0].m_share == 5.0
                assert Known().m_rest() == 65.0 and not panel.m_next.winfo_manager()
                app.m_window.update()

            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.GENERAL)
        except Exception:
            raise
        finally:
            pass
