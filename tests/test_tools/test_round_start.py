"""The start of a round: the user's recipe, for NEAT and for HYBRID (plan FP1-TRAIN D42)."""

import json
import os
import pickle
import time
from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_guided_reproduction import TestGuidedReproduction as Breeding
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.champion_seeder.utils import Champion_Variants
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.liked_network_store import LikedNetworkStore
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.round_founders import RoundFounders
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.round_pipeline import RoundPipeline
from tools.vad_training.round_recipe import RoundRecipe
from tools.vad_training.training_settings import TrainingSettings

neat = pytest.importorskip("neat")
FACTS = {"noise": 0.2, "whisper": 0.0, "kinds": [0.8] * 3, "placement": [0.2] * 5,
         "width": [0.2] * 5}


class TestRoundStart:
    """Five NEAT and five HYBRID runs end, two networks are liked, the next round begins."""

    @staticmethod
    def c_Networks(folder: Path, count: int) -> list[Any]:
        """Networks that all differ, with a few hidden neurons."""
        try:
            first = next(iter(Breeding.c_Population(folder).population.values()))
            return Champion_Variants(first, count, 0.3, 5)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_World(folder: Path) -> tuple[ChampionSeeder, list[Any]]:
        """NEAT 3 and HYBRID 2 lead; each run has a best network and another last winner."""
        try:
            networks = TestRoundStart.c_Networks(folder, 22)
            root = folder / "runs"
            store = EvolutionRunStore(root)
            for place in range(10):
                kind, seed = ("neat", "hybrid")[place // 5], place % 5
                link = EvolutionRunFolder(root / f"{kind}_seed{seed}")
                best, last = networks[2 * place], networks[2 * place + 1]
                error = 0.1 if (kind, seed) in (("neat", 2), ("hybrid", 1)) else 0.2
                link.m_write_status(state="finished", facts={**FACTS, "opening_error": error})
                link.m_save_winner(0, last)
                (link.m_path / link.FRONT_RUNNER).write_bytes(pickle.dumps((0.5, best)))
                (link.m_path / "history.jsonl").write_text(
                    json.dumps({"generation": 0, "best_dev_loss": 0.5}), encoding="utf-8"
                )
            likes = LikedNetworkStore(root)
            for seed in (0, 1):
                row = {"name": f"NEAT {seed + 1}", "state": "finished", "folder": ""}
                likes.m_like(row, LikedNetwork(networks[20 + seed], "test"))
            assert store.m_new_round() == 2
            return ChampionSeeder(store), networks
        except Exception:
            raise
        finally:
            pass

    def test_recipe_counts(self, tmp_path: Path) -> None:
        """142 networks with two likes, 66 without; one network never enters twice."""
        try:
            seeder, networks = self.c_World(tmp_path)
            parents, chosen = seeder.m_gather("neat")
            assert chosen is not None and chosen["name"] == "NEAT 3"
            assert LikedNetwork.s_Mark(parents.m_best) == LikedNetwork.s_Mark(networks[4])
            assert LikedNetwork.s_Mark(parents.m_guest) == LikedNetwork.s_Mark(networks[12])

            def Count() -> int:
                """Networks that the recipe makes."""
                rows = RoundRecipe.s_Rows(parents)
                return sum(row[2] * (int(row[3]) + row[4]) for row in rows)

            # the best network is also its runner's best one, so it enters once, not twice
            assert len(parents.m_unchanged()) == 12 and Count() == 142 - 1
            liked, parents.m_likes = parents.m_likes, []
            assert Count() == 66 - 1
            parents.m_likes = liked
            made = RoundFounders(
                lambda first, second: ("cross", first, second), lambda one: ("changed", one),
                lambda one: one, __import__("random").Random(0),
            )
            full = made.m_build(parents, 1000)
            assert len(full) == 141 and all(origin is not None for _, origin in full[:12])
            guests = {id(genome) for genome in parents.m_guests}
            for genome, _ in full:
                changed = isinstance(genome, tuple) and genome[0] == "changed"
                entry = genome[1] if changed else genome
                assert id(entry) not in guests, "HYBRID networks only enter through children"
                if isinstance(entry, tuple) and entry[0] == "cross":
                    assert id(entry[1]) not in guests, "and never give the frame"
            small = made.m_build(parents, 50)
            assert len(small) == 50 and [o for _, o in small[:12]] == parents.m_unchanged()
            assert len(made.m_build(parents, 5)) == 5
        except Exception:
            raise
        finally:
            pass

    def test_parents_survive_the_file(self, tmp_path: Path) -> None:
        """Networks of one runner get the same new neuron numbers, strangers do not."""
        try:
            seeder, _ = self.c_World(tmp_path)
            folder = tmp_path / "runs/round2/neat_seed0"
            folder.mkdir(parents=True)
            TrainingSettings("neat").m_save(folder)
            assert seeder.m_give(folder, "neat") == "NEAT 3"
            parents, given = RoundParents.s_Load(folder), []
            assert parents.m_best is parents.m_bests[2]
            parents.m_renew(lambda genome, names: given.append(id(names)) or genome)
            assert len(given) == 22 - 5, "ten of NEAT, two likes and five HYBRID networks"
            assert len(set(given)) == 10, "likes belong to their runner"
            assert RoundParents.s_Load(tmp_path).m_best is None
        except Exception:
            raise
        finally:
            pass

    def test_copies_of_large_networks_stay_out(self, tmp_path: Path) -> None:
        """What earlier rules copied into NEAT is not taken for NEAT's own work."""
        try:
            from tests.test_tools.test_simplifying import TestSimplifying

            large = TestSimplifying.c_Network(20)
            large.connections.popitem()
            size = {"neurons": 20, "links": 600}
            assert ChampionSeeder.s_IsCopy(large, [{"neurons": 5, "links": 9}, size])
            assert not ChampionSeeder.s_IsCopy(large, [{"neurons": 20, "links": 780}])
            small = TestSimplifying.c_Network(3)
            assert not ChampionSeeder.s_IsCopy(small, [{"neurons": 3, "links": 90}])
            seeder, _ = self.c_World(tmp_path)
            assert len(seeder.m_gather("neat")[0].m_bests) == 5
        except Exception:
            raise
        finally:
            pass

    def test_likes_count_for_one_round(self, tmp_path: Path) -> None:
        """Only the likes of the round before are used; older ones are skipped."""
        try:
            seeder, _ = self.c_World(tmp_path)
            assert len(seeder.m_gather("neat")[0].m_likes) == 2
            assert len(seeder.m_gather("hybrid")[0].m_likes) == 2
            store, again = EvolutionRunStore(tmp_path / "runs"), tmp_path / "runs/round2/gru_seed0"
            again.mkdir(parents=True)
            (again / "history.jsonl").write_text('{"step": 1}', encoding="utf-8")
            assert store.m_new_round() == 3
            parents, chosen = seeder.m_gather("neat")
            assert not parents.m_likes and len(parents.m_bests) == 5, "NEAT rested in round 2"
            assert chosen is not None and chosen["name"] == "NEAT 3"
        except Exception:
            raise
        finally:
            pass

    def test_first_neat_generation(self, tmp_path: Path) -> None:
        """Founders first, the rest random; unchanged ones are protected, the pool breeds."""
        try:
            from tools.vad_training.formant_neat_trainer.utils import Formant_Found

            seeder, _ = self.c_World(tmp_path)
            folder = tmp_path / "run"
            folder.mkdir()
            plan = TrainingSettings("neat")
            plan.m_save(folder)
            seeder.m_give(folder, "neat")
            population = Breeding.c_Population(tmp_path)
            extra = population.reproduction.create_new(
                population.config.genome_type, population.config.genome_config, 140
            )
            population.population.update(extra)
            population.config.pop_size = 200
            assert Formant_Found(population, folder, plan) == 141
            breeding, rules = population.reproduction, population.config.reproduction_config
            assert len(population.population) == 200 and len(rules.guided_kept) == 12
            assert len(rules.guided_liked) == 2 and len(breeding.m_randoms.m_get_pool()) == 59
            assert all(genome.key == key for key, genome in population.population.items())
            assert not breeding.m_get_newest()
            kept = {genome.key for genome, _ in rules.guided_kept}
            pool = breeding.m_randoms.m_get_pool()
            for _ in range(3):
                before = set(population.population)
                population.run(lambda genomes, _: [
                    setattr(genome, "fitness", 1.0 if key in kept else -float(key))
                    for key, genome in genomes
                ], 1)
                assert len(population.population) == 200 and kept <= set(population.population)
                grown = [key for key in population.population if key not in before
                         and len(breeding.ancestors[key]) == 1
                         and set(breeding.ancestors[key]) <= kept]
                assert len(grown) >= 10, "the winner takes neurons of random networks"
            assert rules.random_pool["left"] == 17
            assert breeding.m_randoms.m_get_pool() != pool
            assert pickle.loads(pickle.dumps(rules)).random_pool["left"] == 17
        except Exception:
            raise
        finally:
            pass

    def test_better_networks_reach_running_runs(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Each new best goes once: of NEAT when its run is over, of HYBRID while it trains."""
        try:
            _, networks = self.c_World(tmp_path)
            folder = tmp_path / "runs/round2/neat_seed0"
            link = EvolutionRunFolder(folder)
            TrainingSettings("neat").m_save(folder)
            link.m_write_status(state="running")
            store = EvolutionRunStore(tmp_path / "runs")
            pipeline = RoundPipeline(store)
            rows = [row for _, group in store.m_read_phases() for row in group]
            rows[0]["rating"] = 0.1
            rows[0]["facts"] = {**FACTS, "opening_error": 0.4}
            assert pipeline.m_share(rows) == 0, "the last round came with the start"
            for place, kind in ((1, "neat"), (11, "hybrid")):
                source = tmp_path / f"runs/{kind}_seed0"
                facts = {**FACTS, "opening_error": 0.1,
                         "links": 5000 if kind == "hybrid" else 60, "neurons": 20}
                state = "running" if kind == "hybrid" else "finished"
                rows[place].update(state=state, rating=0.5, folder=str(source), facts=facts)
            assert pipeline.m_share(rows) == 3 and pipeline.m_share(rows) == 0
            requests = [request for _, request in link.m_take_commands()]
            assert [request.m_mate is None for request in requests] == [True, True, False]
            assert LikedNetwork.s_Mark(requests[2].m_mate) == LikedNetwork.s_Mark(networks[0])
            winner = tmp_path / "runs/hybrid_seed0" / link.FRONT_RUNNER
            winner.write_bytes(pickle.dumps((0.4, networks[3])))
            os.utime(winner, (time.time() + 9, time.time() + 9))
            assert pipeline.m_share(rows) == 2, "a new best goes at once"
            again = [request for _, request in link.m_take_commands()]
            assert LikedNetwork.s_Mark(again[0].m_genome) == LikedNetwork.s_Mark(networks[3])
            monkeypatch.setitem(RoundClock.VALUES, RoundClock.GUEST_NEURONS, (0, 0, 160))
            os.utime(winner, (time.time() + 19, time.time() + 19))
            assert pipeline.m_share(rows) == 1, "of a large one only children enter"

            population = Breeding.c_Population(tmp_path)
            assert population.reproduction.m_queue(requests[2])
            population.run(Breeding.c_Score, 1)
            keys = population.reproduction.ancestors
            bred = [key for key in population.population if keys[key] == (requests[2].m_parent_id,)]
            marks = {LikedNetwork.s_Mark(population.population[key]) for key in bred}
            assert len(bred) >= RoundClock.STANDARD[RoundClock.SHARED]
            assert len(population.population) == 60
            assert not marks & {LikedNetwork.s_Mark(requests[2].m_genome)}
        except Exception:
            raise
        finally:
            pass
