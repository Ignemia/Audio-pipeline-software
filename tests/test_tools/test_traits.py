"""Structures that make networks better or worse are found, and passed on by their label."""

import copy
import random
import time
from itertools import count
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.trait import Trait
from tools.vad_training.trait_breeder import TraitBreeder
from tools.vad_training.trait_finder import TraitFinder
from tools.vad_training.trait_injector import TraitInjector
from tools.vad_training.trait_library import TraitLibrary
from tools.vad_training.trait_pool import TraitPool
from tools.vad_training.trait_reader import TraitReader
from tools.vad_training.trait_store import TraitStore
from tools.vad_training.trait_words import TraitWords


class TestTraits:
    """Networks with 16 inputs, wired by hand or at random."""

    INPUTS: int = 16
    GOOD: Trait = Trait(((-10, 1, -1), (-5, 1, 1), (-2, 1, 1)), 0.1, 9.0)
    BAD: Trait = Trait(((-8, 1, -1), (-3, 1, 1)), -0.1, -8.0)
    # neuron 1 hears inputs 1 and 4 and speaks to neuron 2, which also hears input 9
    CHAIN: Trait = Trait(Trait.s_Sorted((
        (-2, 1, 1), (-5, 1, 1), (1, 2, 1), (-10, 2, -1)))[0], 0.1, 9.0)

    @staticmethod
    def c_Network(key: int, *neurons: dict[int, float], out: float = 1.0) -> Any:
        """Return a network; every neuron is given by its inputs from 0 with their weights."""
        try:
            nodes = {number: SimpleNamespace(key=number, bias=0.0, time_constant=1.0)
                     for number in (*range(N.OUTPUT_COUNT),
                                    *range(20, 20 + len(neurons)))}
            links = {}
            for place, heard in enumerate(neurons):
                links.update({(-one - 1, 20 + place): weight for one, weight in heard.items()})
                links[20 + place, N.OPEN] = out
            return SimpleNamespace(key=key, nodes=nodes, fitness=-0.5, layer_plan={}, connections={
                ends: SimpleNamespace(key=ends, weight=weight, enabled=True, innovation=1)
                for ends, weight in links.items()})
        except Exception:
            raise
        finally:
            pass

    def m_random(self, dice: random.Random, key: int) -> Any:
        """Return a network with one to five random neurons, some of which turn the sign."""
        try:
            neurons = [{place: dice.gauss(0.0, 1.0)
                        for place in dice.sample(range(self.INPUTS), 6)}
                       for _ in range(dice.randint(1, 5))]
            return self.c_Network(key, *neurons, out=dice.choice((-1.0, 1.0)))
        except Exception:
            raise
        finally:
            pass

    def m_has(self, genome: Any, trait: Trait) -> bool:
        """Return whether a network has a trait."""
        try:
            return bool(TraitReader.s_Of(genome, [trait]))
        except Exception:
            raise
        finally:
            pass

    def test_same_structure_however_it_is_wired(self) -> None:
        """The sign is that of the effect on the gate, also through other neurons."""
        try:
            plain = self.c_Network(1, {1: 0.5, 4: 2.0, 9: -1.0})
            turned = self.c_Network(2, {1: -0.5, 4: -2.0, 9: 1.0}, out=-1.0)
            behind = self.c_Network(3, {1: -0.5, 4: -2.0, 9: 1.0}, {0: 1.0})
            link = behind.connections.pop((20, N.OPEN))
            behind.connections[20, 21] = SimpleNamespace(**{**vars(link), "weight": -0.3})
            for genome in (plain, turned, behind):
                assert self.m_has(genome, self.GOOD) and not self.m_has(genome, self.BAD)
            opposite = self.c_Network(4, {1: 0.5, 4: 2.0, 9: 1.0})
            apart = self.c_Network(5, {1: 0.5, 4: 2.0}, {9: -1.0})
            assert not self.m_has(opposite, self.GOOD) and not self.m_has(apart, self.GOOD)
            silent = self.c_Network(6, {1: 0.5, 4: 2.0, 9: -1.0}, out=0.0)
            assert not self.m_has(silent, self.GOOD), "it moves nothing"
            assert self.GOOD.m_label() == "D" and self.BAD.m_label() == "R"
            assert Trait.s_FromDict(self.GOOD.m_to_dict()) == self.GOOD
        except Exception:
            raise
        finally:
            pass

    def test_chains(self) -> None:
        """Several neurons in a row are one trait, whatever numbers and signs they have and
        whatever else they are linked to.
        """
        try:
            def Chain(turn: float, more: dict[int, float]) -> Any:
                """Return a network with the chain, one neuron of it turned round."""
                made = self.c_Network(1, {9: -1.0, **more}, {1: turn, 4: 0.8 * turn, 12: 0.5})
                made.connections[21, 20] = SimpleNamespace(
                    key=(21, 20), weight=0.9 * turn, enabled=True, innovation=1)
                del made.connections[21, N.OPEN]
                return made

            for genome in (Chain(1.0, {}), Chain(-1.0, {5: 0.7, 13: -0.6}), Chain(1.0, {1: -0.9})):
                assert self.m_has(genome, self.CHAIN)
                neurons = TraitReader.s_Of(genome, [self.CHAIN])[0][1]
                assert set(neurons) == {20, 21}
            broken = Chain(1.0, {})
            broken.connections[21, 20].weight = -0.9
            assert not self.m_has(broken, self.CHAIN)
            other = Trait.s_Sorted(((-10, 1, -1), (2, 1, 1), (-5, 2, 1), (-2, 2, 1)))[0]
            assert other == self.CHAIN.m_links, "the numbers of its neurons do not matter"
            assert "A(" in TraitWords.s_Short(self.CHAIN, ()) and self.CHAIN.m_neurons() == 2
            child, parent = self.c_Network(3, {0: 1.0}, {3: 0.1}, {5: 0.2}), Chain(1.0, {})
            assert self.m_breeder(parent, child, more=(self.CHAIN,)).m_pass(child, parent, child)
            assert self.m_has(child, self.CHAIN) and len(child.nodes) == N.OUTPUT_COUNT + 3
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("hidden", ["GOOD", "CHAIN"])
    def test_finds_what_was_hidden(self, hidden: str) -> None:
        """One piece helps and one harms, in noise nearly as large; both are found in one
        generation between all other connections, and in pure noise nothing is.
        """
        try:
            dice, noise = random.Random(1), np.random.default_rng(1)
            members, good = [self.m_random(dice, key) for key in range(1500)], getattr(self, hidden)
            for member in members[::12]:
                if hidden == "GOOD":
                    member.connections.update({
                        (-one - 1, 20): SimpleNamespace(
                            key=(-one - 1, 20), weight=weight, enabled=True, innovation=1)
                        for one, weight in ((1, 1.5), (4, 1.5), (9, -1.5))})
                else:
                    member.nodes.update({key: SimpleNamespace(
                        key=key, bias=0.0, time_constant=1.0) for key in (30, 31)})
                    member.connections.update({ends: SimpleNamespace(
                        key=ends, weight=weight, enabled=True, innovation=1)
                        for ends, weight in {
                            (-2, 30): 1.5, (-5, 30): 1.5, (30, 31): 1.5, (-10, 31): -1.5,
                            (31, N.OPEN): 1.0, (-dice.randint(11, 16), 30): dice.gauss(0.0, 1.0),
                            (-dice.randint(11, 16), 31): dice.gauss(0.0, 1.0)}.items()})
                member.connections[20, N.OPEN].weight = 1.0
            quality = noise.normal(0.5, 0.05, len(members))
            chance = TraitFinder(members, quality).m_find(6, 3, 5.5, 0)
            assert not chance, [one.m_key() for one, _ in chance]
            quality += 0.06 * np.array([self.m_has(one, good) for one in members])
            quality -= 0.06 * np.array([self.m_has(one, self.BAD) for one in members])
            found = [one for one, _ in TraitFinder(members, quality).m_find(6, 3, 4.0, 7)]

            def Close(wanted: Trait, label: str) -> bool:
                """Return whether something found is the hidden piece or most of it."""
                carriers = {place for place, one in enumerate(members) if self.m_has(one, wanted)}
                return any(one.m_label() == label and TraitFinder.s_IsAlike(
                    dict.fromkeys(carriers), dict.fromkeys(
                        place for place, member in enumerate(members) if self.m_has(member, one)))
                    for one in found)

            assert Close(good, "D") and Close(self.BAD, "R"), [one.m_key() for one in found]
            assert found[0].m_found == 7 and abs(found[0].m_sure) >= 4.0
            if hidden == "CHAIN":
                assert max(one.m_neurons() for one in found if one.m_label() == "D") == 2
        except Exception:
            raise
        finally:
            pass

    def test_copies_are_no_proof(self) -> None:
        """A good family with one piece in common makes no trait: the rest of it may be why."""
        try:
            dice = random.Random(4)
            members = [self.m_random(dice, key) for key in range(400)]
            first = self.c_Network(0, {1: 1.0, 4: 1.0, 9: -1.0, 12: 0.9, 13: -0.8})
            family = [copy.deepcopy(first) for _ in range(60)]
            quality = np.random.default_rng(4).normal(0.5, 0.02, 460)
            quality[400:] += 0.2
            for trait, _ in TraitFinder([*members, *family], quality).m_find(6, 3, 4.0, 0):
                assert not self.m_has(first, trait) or trait.m_effect <= 0.0, trait.m_key()
        except Exception:
            raise
        finally:
            pass

    def m_breeder(self, *parents: Any, chance: float = 1.0, more: tuple[Trait, ...] = ()) -> Any:
        """Return a breeder that knows which of the parents have the two traits."""
        try:
            traits, numbers = [self.GOOD, self.BAD, *more], count(100)
            carriers = {trait.m_key(): {
                one.key: found[0][1] for one in parents
                if (found := TraitReader.s_Of(one, [trait]))} for trait in traits}
            return TraitBreeder(traits, carriers, chance,
                                lambda _: next(numbers), lambda *_: next(numbers))
        except Exception:
            raise
        finally:
            pass

    def test_rules_of_breeding(self) -> None:
        """Dominant: one parent is enough. Recessive: only from both, never against a dominant
        one, and never for a larger network.
        """
        try:
            good = self.c_Network(1, {1: 0.5, 4: 2.0, 9: -1.0}, {0: 0.1})
            bad = self.c_Network(2, {2: 1.0, 7: -1.0, 5: 0.2}, {3: 0.4})
            plain = self.c_Network(3, {0: 1.0}, {3: 1.0})
            child = copy.deepcopy(plain)
            assert self.m_breeder(good, plain).m_pass(child, good, plain)
            assert self.m_has(child, self.GOOD) and len(child.nodes) == len(good.nodes)
            child = copy.deepcopy(plain)
            assert not self.m_breeder(good, plain, chance=0.0).m_pass(child, good, plain)
            assert not self.m_has(child, self.GOOD)
            child = copy.deepcopy(bad)
            assert self.m_breeder(bad, plain).m_pass(child, bad, plain)
            assert not self.m_has(child, self.BAD), "only one parent has it"
            child, other = copy.deepcopy(bad), copy.deepcopy(bad)
            other.key = 4
            self.m_breeder(bad, other).m_pass(child, bad, other)
            assert self.m_has(child, self.BAD), "both have it"
            child = self.c_Network(0, {0: 1.0})
            self.m_breeder(bad, other).m_pass(child, bad, other)
            assert self.m_has(child, self.BAD) and len(child.nodes) == len(bad.nodes)
            child = copy.deepcopy(plain)
            self.m_breeder(bad, other).m_pass(child, bad, other)
            assert not self.m_has(child, self.BAD), "there is no room for it"
            against = Trait(((-4, 1, 1), (-3, 1, -1)), 0.2, 12.0)
            strong = [self.c_Network(key, {2: -1.0, 3: 1.0}, {2: 1.0, 7: -1.0})
                      for key in (7, 8)]
            child = copy.deepcopy(strong[0])
            self.m_breeder(*strong, more=(against,)).m_pass(child, *strong)
            assert self.m_has(child, against) and not self.m_has(child, self.BAD), "D wins"
        except Exception:
            raise
        finally:
            pass

    def test_pool_and_library(self, tmp_path: Path) -> None:
        """Known traits are watched from generation to generation; names outlive the round."""
        try:
            dice, plan = random.Random(2), TrainingSettings("neat")
            members = [self.m_random(dice, key) for key in range(600)]
            quality = 0.5 + 0.1 * np.array([self.m_has(one, self.BAD) for one in members])
            rules = SimpleNamespace()
            pool = TraitPool.s_Of(rules)
            assert TraitPool.s_Of(rules) is pool and pool.m_breeder(None) is None
            assert pool.m_look(members, quality, plan, 0) > 0
            first = max(pool.m_traits, key=lambda one: one.m_sure)
            assert first.m_label() == "D" and first.m_wanted().keys() & {2, 7}, "here it helps"
            def Known() -> dict[str, Trait]:
                """Return what the pool knows, by key."""
                return {one.m_key(): one for one in pool.m_traits}

            plan.m_change({"trait_give_up": 3})
            store = TraitStore(tmp_path / "round1/speech/stage1-1", (50.0,))
            assert store.m_path == tmp_path / "traits/speech.json"
            pool.m_look(members, quality, plan, 1, store)
            first = Known()[max(store.m_load(), key=lambda one: one.m_sure).m_key()]
            assert first.m_weights, "it can be built into another network"
            pool.m_look(members, 1.0 - quality, plan, 2, store)
            assert Known()[first.m_key()].m_misses == 1, "one bad generation is not enough"
            other = TraitPool()  # a new round of the same runner
            other.m_look(members[:8], quality[:8], plan, 0, store)
            assert first.m_key() in {one.m_key() for one in other.m_traits}, "it is kept"
            for generation in (3, 4):
                pool.m_look(members, 1.0 - quality, plan, generation, store)
            assert Known().get(first.m_key(), Trait((), m_effect=-1.0)).m_effect <= 0.0
            assert first.m_key() not in {one.m_key() for one in store.m_load()
                                         if one.m_effect > 0.0}, "given up"
            assert TraitStore(tmp_path / "round1/speech/stage1-1", (80.0,)).m_load() == []
            pool.m_look(members, quality, plan, 5)
            assert pool.m_save(tmp_path, 2, (50.0,))
            read = TraitPool.s_Read(tmp_path)
            assert (read["generation"], read["times"]) == (2, (50.0,))
            assert len(read["traits"]) == len(pool.m_traits) <= plan.m_get("trait_most")
            assert TraitPool.s_Read(tmp_path / "none")["traits"] == []
            plan.m_change({"trait_chance": 0})
            assert pool.m_look(members, quality, plan, 3) == 0
            library = TraitLibrary(tmp_path)
            assert library.m_save(" Deep hum ", self.GOOD, (50.0,), "speech", "20.1.1")
            assert library.m_save("Hiss", self.BAD, (50.0,), "speech", "20.1.1")
            assert library.m_save("Low hum", self.GOOD, (50.0,), "speech", "20.1.1")
            assert [one["name"] for one in library.m_all()] == ["Low hum", "Hiss"]
            assert library.m_names()[library.s_Id(self.GOOD, (50.0,))] == "Low hum"
            for name in ("", "hiss", "x" * 41):
                with pytest.raises(ValueError):
                    library.m_save(name, self.GOOD, (50.0,), "speech", "")
            assert library.m_remove(library.s_Id(self.BAD, (50.0,))) and len(library.m_all()) == 1
            assert not library.m_remove("nothing")
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Traced(key: int, **heard: dict[int, float]) -> Any:
        """Return a network with trait neurons; own, others and noise give what each hears."""
        try:
            made = TestTraits.c_Network(key, {0: 0.3})
            made.answers = AnswerNeurons.KEYS
            del made.connections[20, N.OPEN]
            links = {(20, made.answers[0]): 0.5}
            for job, place in zip(AnswerNeurons.ROLES, made.answers, strict=True):
                made.nodes[place] = SimpleNamespace(key=place, bias=0.0, time_constant=1.0)
                links[place, N.OPEN] = 1.0 if job == "own" else -1.0
                links.update({(-one - 1, place): weight
                              for one, weight in heard.get(job, {}).items()})
            made.connections.update({ends: SimpleNamespace(
                key=ends, weight=weight, enabled=True, innovation=1)
                for ends, weight in links.items()})
            return made
        except Exception:
            raise
        finally:
            pass

    def test_traits_of_the_trait_neurons(self, tmp_path: Path) -> None:
        """What leads into a trait neuron is found with its job, and built into others."""
        try:
            dice, noise = random.Random(7), np.random.default_rng(7)

            def Heard() -> dict[int, float]:
                """Return some random inputs; networks differ in size."""
                return {one: dice.gauss(0.0, 1.0)
                        for one in dice.sample(range(self.INPUTS), dice.randint(1, 8))}

            members = [self.c_Traced(key, own=Heard(), others=Heard(), noise=Heard())
                       for key in range(900)]
            hidden = Trait(((-7, 0, -1), (-4, 0, 1), (-2, 0, 1)), 0.1, 9.0, m_job="noise")
            for member in members[::9]:
                for source, weight in ((-2, 1.5), (-4, 1.5), (-7, -1.5)):
                    ends = (source, member.answers[2])
                    member.connections[ends] = SimpleNamespace(
                        key=ends, weight=weight, enabled=True, innovation=1)
            quality = noise.normal(0.5, 0.05, len(members))
            quality += 0.07 * np.array([self.m_has(one, hidden) for one in members])
            plan, pool = TrainingSettings("neat"), TraitPool()
            store = TraitStore(tmp_path, ())
            assert pool.m_look(members, quality, plan, 4, store) > 0
            best = max(pool.m_traits, key=lambda one: one.m_sure)
            assert best.m_job == "noise" and best.m_key().startswith("noise ")
            assert {source for source, _, _ in best.m_links} <= {-7, -4, -2}
            assert TraitWords.s_Job(best) == "Refuse noise" and best.m_weights
            assert "refuse noise" in TraitWords.s_Long(best, (), 1000.0).lower()
            carrier = next(one for one in members if self.m_has(one, best))
            assert TraitReader.s_Of(carrier, [best])[0][1][-1] == carrier.answers[2]
            assert Trait.s_FromDict(best.m_to_dict()) == best
            fresh = self.c_Traced(5000, own={0: 1.0})
            numbers = count(100)
            injector = TraitInjector(lambda _: next(numbers), lambda *_: next(numbers))
            assert not self.m_has(fresh, best) and injector.m_give(fresh, best)
            assert self.m_has(fresh, best) and not injector.m_give(fresh, best)
            chained = Trait(Trait.s_Sorted(((-9, 1, 1), (-11, 1, 1), (1, 0, 1)))[0], 0.1, 9.0,
                            m_job="own", m_weights=(1.0, 1.0, 1.0),
                            m_nodes=((0.1, 2.0, 1.0),))
            assert injector.m_give(fresh, chained) and self.m_has(fresh, chained)
            parent, child = copy.deepcopy(fresh), self.c_Traced(5001, own={0: 1.0})
            child.nodes.update({21: SimpleNamespace(key=21, bias=0.0, time_constant=1.0)})
            carriers = {one.m_key(): {parent.key: TraitReader.s_Match(TraitReader.s_Graph(
                parent, TraitReader.s_Goal(parent, one.m_job) or N.OPEN), one) or ()}
                for one in (best, chained)}
            breeder = TraitBreeder([best, chained], carriers, 1.0,
                                   lambda _: next(numbers), lambda *_: next(numbers))
            assert breeder.m_pass(child, parent, child)
            assert self.m_has(child, best) and self.m_has(child, chained)
        except Exception:
            raise
        finally:
            pass

    def test_in_the_window(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """The round's traits, those of the drawn network, and giving one a name."""
        try:
            runs = Studio.c_Runs(tmp_path)
            home = StepFolder.s_Of(runs / "specialists/round1", "speech", 1)
            genome = EvolutionRunFolder(home.m_path).m_read_genome()
            graph = TraitReader.s_Graph(genome)
            neuron = next(key for key, (heard, _) in graph.items()
                          if sum(source < 0 for source in heard) > 1)
            own = sorted((source, 1, sign) for source, sign in graph[neuron][0].items()
                         if source < 0)[:2]
            mine = Trait(tuple(own), 0.05, 7.0, 3, 4, 0.25)
            other = Trait(tuple((*link[:2], -link[2]) for link in own), -0.02, -5.0, 3, 4, 0.1)
            StepFolder.s_Store(home.m_path / TraitPool.FILE, {
                "generation": 4, "times": [], "traits": [mine.m_to_dict(), other.m_to_dict()]})
            carried = [one.m_key() for one, _ in TraitReader.s_Of(
                genome, [mine, other])]

            def Visit(app: Any, page: Any) -> None:
                """Open the first round of speech."""
                lists, charts = Studio.c_Part(page, "lists"), Studio.c_Part(page, "charts")
                assert page.m_open("speech", str(home.m_path)) and lists.m_turn(lists.TRAITS)
                table = lists.m_traits.m_list.m_table
                assert list(table.get_children()) == carried and carried[0] == mine.m_key()
                assert table.item(mine.m_key(), "values")[2] == "D"
                assert page.m_turn(charts.TRAITS)
                view = charts.m_traits
                rows = view.m_list.m_table
                assert len(rows.get_children()) == 2 and not view.m_name.winfo_manager()
                rows.selection_set(rows.get_children()[0])
                app.m_window.update()
                assert "generation 3" in view.m_words.cget("text")
                marked = Studio.c_Part(Studio.c_Part(page, "drawing").m_canvas, "picked")
                assert marked is not None and set(marked) <= set(graph)
                view.m_name.insert(0, "Deep hum")
                assert view.m_typed(), "no button: it is saved a moment after the last key"
                ends = time.monotonic() + 5.0
                while not view.m_library.m_all() and time.monotonic() < ends:
                    app.m_window.update()
                    time.sleep(0.02)
                assert rows.item(rows.get_children()[0], "values")[0] == (
                    "Deep hum")
                assert table.item(mine.m_key(), "values")[0] == "Deep hum"
                assert view.m_turn(view.LIBRARY) is not None and len(rows.get_children()) == 1
                rows.selection_set(rows.get_children()[0])
                app.m_window.update()
                assert "Speech" in view.m_words.cget("text") and view.m_remove()
                assert not rows.get_children() and "Deep" not in table.item(
                    mine.m_key(), "values")[0]
                assert page.m_open("joined") and not table.get_children()

            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.MODELS)
        except Exception:
            raise
        finally:
            pass

    def test_in_a_real_training(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Every generation writes its traits, and a new round begins with those of its
        runner.
        """
        try:
            pytest.importorskip("neat")
            special = Rounds.c_Quick(tmp_path, monkeypatch)
            plan = TrainingSettings.s_Load(special.m_root.parent, "neat")
            plan.m_change({"population": 150, "trait_sure": 3})
            plan.m_save(special.m_root.parent)
            step = ProgramStep(M.NEAT, 0.3)
            root = special.m_plan(TrainingProgram("real").m_add({"singing": step}))
            runner, earlier = root.parent / "traits" / "singing.json", set()
            for turn in (1, 2):
                home = StepFolder.s_Of(root, "singing", 1, turn)
                home.m_order(step)
                assert SpecialistRound.s_Work(home.m_path, tmp_path) == 0
                read = TraitPool.s_Read(home.m_path)
                assert read["generation"] >= 1 and read["traits"]
                kept = TraitStore(home.m_path, NetworkShape.s_Lookback()).m_load()
                assert runner.is_file() and {one.m_key() for one in kept} == {
                    one.m_key() for one in read["traits"]}
                assert turn == 1 or earlier & {one.m_key() for one in kept}, "handed over"
                earlier = {one.m_key() for one in kept}
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()
