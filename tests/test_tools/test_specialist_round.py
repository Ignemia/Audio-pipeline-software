"""The specialists' round: order, runner limit, retries, changes on the way, and the real work."""

import pickle
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from src.dsp_core import VoiceKind
from tests.test_tools.test_specialist_joiner import TestSpecialistJoiner as Joined
from tools.vad_training import specialist_round as package
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gpu_priority import GpuPriority
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.sound_trainer import SoundTrainer
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Beat
from tools.vad_training.training_settings import TrainingSettings

pytest.importorskip("neat")
pytest.importorskip("torch")
module = __import__(package.SpecialistRound.__module__, fromlist=["SpecialistRound"])


class TestSpecialistRound:
    """No real process is started; what the processes do is tested on its own, on the processor."""

    @staticmethod
    def c_Round(folder: Path) -> tuple[SpecialistRound, EvolutionRunStore]:
        """An empty runs folder and its specialists."""
        try:
            store = EvolutionRunStore(folder / "runs")
            store.m_root.mkdir(parents=True)
            return SpecialistRound(store, folder), store
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Leader(folder: Path, patch: pytest.MonkeyPatch) -> Path:
        """Let a made-up network be the best one of the normal rounds."""
        try:
            path = folder / "leader.pkl"
            path.write_bytes(pickle.dumps((0.1, Joined.c_Parts(folder)[VoiceKind.SPEECH])))
            found = {"name": "NEAT 1", "file": str(path), "rating": 0.8}
            patch.setattr(ChampionSeeder, "m_find", lambda *_: found)
            return path
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Scenes(folder: Path) -> Path:
        """A few scenes in which the bands say what is heard."""
        try:
            dice, features = np.random.default_rng(4), folder / "features"
            features.mkdir()
            for split in ("train", "dev"):
                labels = np.repeat(dice.integers(0, 4, (16, 4), dtype=np.int8), 25, axis=1)
                sound = dice.normal(0.0, 0.3, (16, 100, K.BAND_COUNT)).astype(np.float32)
                for kind in VoiceKind:
                    sound[:, :, int(kind)] += labels == int(kind)
                np.savez(features / f"features_{split}.npz", features=sound, labels=labels,
                         bands=np.full((16, 5, 2), np.nan))
            return features
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Program(name: str = "mine") -> TrainingProgram:
        """Two stages of all four sounds, then the whole network."""
        try:
            row = {sound: ProgramStep(M.HYBRID) for sound in TrainingProgram.SOUNDS}
            made = TrainingProgram(name).m_add({**row, "noise": ProgramStep(M.HYBRID, m_place=1),
                                                "speech": ProgramStep(M.HYBRID, m_place=2)})
            return made.m_add({**row, "joined": ProgramStep(M.JOIN), "small": ProgramStep()})
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Best(folder: Path, sound: str, genome: Any) -> Path:
        """Let a sound have a network."""
        try:
            (folder / sound).mkdir(parents=True, exist_ok=True)
            path = folder / sound / EvolutionRunFolder.FRONT_RUNNER
            path.write_bytes(pickle.dumps((0.1, genome)))
            return path
        except Exception:
            raise
        finally:
            pass

    def test_start_is_refused_while_rounds_train(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Never both kinds at once, never twice, and never what cannot be played."""
        try:
            started: list[Any] = []
            monkeypatch.setattr(module, "Queue_Spawn", lambda *part: started.append(part))
            special, store = self.c_Round(tmp_path)
            assert special.m_rows() == [] and special.m_program() is None
            assert "empty" in special.m_start(2, TrainingProgram("nothing"))
            Queue_Beat(store.m_root / TrainingRunQueue.STATE_FILE)
            assert special.m_start(2, self.c_Program()) == SpecialistRound.BUSY and not started
            (store.m_root / TrainingRunQueue.STATE_FILE).unlink()
            assert special.m_start(2, self.c_Program()) == "" and len(started) == 1
            command = started[0][0]
            assert command[command.index("--runners") + 1] == "2"
            assert special.m_is_active() and "already" in special.m_start(2, self.c_Program())
            assert not TrainingRunQueue(store, tmp_path).m_start_queue({"neat": 1})
            assert not (store.m_root / "phases.json").exists(), "the normal plan is left alone"
        except Exception:
            raise
        finally:
            pass

    def test_goes_on_or_begins_anew(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An open program goes on, changed where nothing began; another one is a new round."""
        try:
            monkeypatch.setattr(module, "Queue_Spawn", lambda *_: None)
            special, _ = self.c_Round(tmp_path)

            def Start(program: TrainingProgram, again: bool = False) -> str:
                """Start as if the last process had ended."""
                (special.m_root / TrainingRunQueue.STATE_FILE).unlink(missing_ok=True)
                return special.m_start(1, program, again)

            assert Start(self.c_Program()) == ""
            folder = special.m_folder()
            assert folder is not None and folder.name == "round1"
            begun = StepFolder.s_Of(folder, "speech", 1)
            assert begun.m_order(ProgramStep(M.HYBRID, 5.0)) and not begun.m_order(ProgramStep())
            longer = self.c_Program().m_add({"speech": ProgramStep(M.GRU)})
            longer.m_rows[0]["speech"] = ProgramStep(M.NEAT, 99.0)
            assert Start(longer) == "" and special.m_folder() == folder
            rows = special.m_rows()
            assert len(rows) == 3 and rows[0]["speech"]["step"].m_minutes == 99.0, "as planned"
            assert Path(rows[0]["speech"]["folder"]) == begun.m_path
            step = begun.m_step()
            assert step is not None and step.m_minutes == 5.0, "as it began"
            without = self.c_Program()
            del without.m_rows[0]["speech"]
            assert "it has begun already" in Start(without)
            other = self.c_Program()
            other.m_sounds["speech"] = type(other.m_sounds["speech"])(100.0)
            assert "hear something else" in Start(other)
            assert Start(self.c_Program("another")) == ""
            assert Path(str(special.m_folder())).name == "round2"
            assert Start(self.c_Program("another"), again=True) == ""
            assert Path(str(special.m_folder())).name == "round3"
        except Exception:
            raise
        finally:
            pass

    def test_order_runner_limit_and_retry(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """At most as many as set; a round waits for the one before; the whole network is alone."""
        try:
            special, _ = self.c_Round(tmp_path)
            folder = special.m_plan(self.c_Program())
            most: dict[str, int] = {}
            begun: list[str] = []
            crashed: list[str] = []
            self.c_Best(folder, "singing", None)

            def Spawn(command: list[str], *_: Any) -> Any:
                """A process that ends after two looks; two steps crash, one of them always."""
                home, looks = StepFolder(Path(command[command.index("--run") + 1])), [0]
                name = f"{home.m_column}{home.m_stage}"
                begun.append(name)
                fails = name == "singing2" or (name == "whisper1" and name not in crashed)
                crashed.extend([name] if fails else [])
                EvolutionRunFolder(home.m_path).m_write_status(state="running")

                def Poll() -> int | None:
                    """End after a while."""
                    looks[0] += 1
                    if looks[0] == 3 and not fails:
                        home.m_finish(right=0.8, rating=0.7)
                    return None if looks[0] < 3 else 0
                return SimpleNamespace(poll=Poll)

            def Room(_: Any, due: dict[str, Any], active: dict[str, Any], *___: Any) -> bool:
                """Always room; notes how many are at work."""
                most[due["column"]] = max(most.get(due["column"], 0), len(active) + 1)
                return True

            monkeypatch.setattr(module, "Queue_Spawn", Spawn)
            monkeypatch.setattr(module, "Queue_Has_Room", Room)
            monkeypatch.setattr(module, "Queue_Keep_Awake", bool)
            monkeypatch.setattr(module.TrainingRunQueue, "CHECK_SECONDS", 0.0)
            assert GpuPriority(special.m_root).m_toggle("singing") == "singing"
            assert special.m_run(2) == 0 and special.m_is_complete()
            assert begun[0] == "singing1", "it has priority"
            assert max(most.values()) == 2 and most["joined"] == most["small"] == 1
            assert begun.count("whisper1") == 2, "it crashed once"
            assert begun.count("singing2") == 2, "without a goal it is not repeated"
            last = max(place for place, name in enumerate(begun) if name.endswith("1"))
            assert all(name.endswith("2") for name in begun[last + 1 :])
            assert begun[-2:] == ["joined2", "small2"]
            assert StepFolder.s_Of(folder, "singing", 2).m_done() == {
                "failed": True, "better": False}
        except Exception:
            raise
        finally:
            pass

    def test_ends_early(self, tmp_path: Path) -> None:
        """At all goals that were asked for, a GRU at work is told to finish, once. The other
        methods look at that themselves.
        """
        try:
            special, _ = self.c_Round(tmp_path)
            step = ProgramStep(M.GRU, 20.0, StepGoals(m_right=90.0, m_own=70.0))
            made = TrainingProgram("mine").m_add({"speech": step})
            folder = StepFolder.s_Of(special.m_plan(made), "speech", 1)
            folder.m_order(step)
            link, hidden = EvolutionRunFolder(folder.m_path), special
            opened: Any = hidden
            opened._SpecialistRound__m_active[str(folder.m_path)] = None
            (folder.m_path / "history.jsonl").write_text(
                '{"generation": 3, "best_dev_loss": 0.1}\n', encoding="utf-8")
            for wrong, own, told in ((0.2, 0.9, []), (0.09, 0.6, []), (0.09, 0.8, ["finish"]),
                                     (0.05, 0.9, [])):
                facts = {"opening_error": wrong, "open_speech": own}
                link.m_write_status(state="running", facts=facts)
                opened._SpecialistRound__m_end_early()
                assert [command for command, _ in link.m_take_commands()] == told
        except Exception:
            raise
        finally:
            pass

    def test_best_network_is_handed_on(self, tmp_path: Path) -> None:
        """A worse result does not replace it; earlier programs and other lookbacks can start."""
        try:
            parts, root = Joined.c_Parts(tmp_path), tmp_path / "runs" / "specialists"
            rule = package.SpecialistRound  # only for its folder names
            old = self.c_Best(root / "round1", "speech", parts[VoiceKind.SPEECH])
            step = StepFolder.s_Of(root / "round2", "speech", 1)
            handover = MethodHandover(step)
            assert MethodHandover.s_Find(root / "round2", "speech") == old.parent
            assert MethodHandover.s_Find(root / "round2", "noise") is None and rule.FOLDER
            store = EvolutionRunStore(tmp_path / "runs")
            genome, source = handover.m_start(ProgramStep(), store)
            assert source == "round1" and set(genome.nodes) == set(parts[VoiceKind.SPEECH].nodes)
            far = genome.connections[next(iter(genome.connections))]
            far.key = (-40, 0)
            genome.connections[far.key] = far
            assert (-40, 0) not in MethodHandover.s_Fit(genome).connections, "nobody hears that"
            NetworkShape.s_Use((400.0,))
            assert (-40, 0) in MethodHandover.s_Fit(genome).connections

            from tools.vad_training.specialist_rule import SpecialistRule
            from tools.vad_training.training_rating import TrainingRating

            given = SpecialistRule.s_Make(TrainingRating())
            for wrong, better in ((0.3, True), (0.4, False), (0.2, True)):
                made = tmp_path / f"made{wrong}"
                made.mkdir()
                for name in (MethodHandover.MODEL, EvolutionRunFolder.FRONT_RUNNER):
                    (made / name).write_text(str(wrong), encoding="utf-8")
                EvolutionRunFolder(made).m_write_status(facts={"opening_error": wrong})
                assert handover.m_keep(made, given) == better
            kept = root / "round2" / "speech" / MethodHandover.MODEL
            assert kept.read_text(encoding="utf-8") == "0.2"
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    @staticmethod
    def c_Quick(folder: Path, patch: pytest.MonkeyPatch) -> SpecialistRound:
        """Return a round whose steps really train, but only for seconds, on the processor."""
        try:
            special, store = TestSpecialistRound.c_Round(folder)
            TestSpecialistRound.c_Scenes(folder)
            TestSpecialistRound.c_Leader(folder, patch)
            patch.setattr("torch.cuda.is_available", lambda: False)
            patch.setattr(ProgramStep, "MINUTES", (0.01, 10.0))
            patch.setattr(SoundTrainer, "LEAST_MINUTES", 0.1)
            quick = {"hybrid": {"train_seconds": 0.2, "scenes": 8, "excerpt": 1, "population": 6,
                                "group": 6, "elites": 1},
                     "neat": {"population": 60, "batches": 1},
                     "gru": {"steps": 20, "generations": 2, "scenes": 8, "units": 16, "seeds": 1}}
            for kind, values in quick.items():
                plan = TrainingSettings(kind)
                plan.m_change(values)
                plan.m_save(store.m_root)
            return special
        except Exception:
            raise
        finally:
            pass

    def test_all_methods_really_work(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """NEAT, HYBRID, GRU and HYBRID again on one sound; then joining with GRU and shrinking."""
        try:
            special = self.c_Quick(tmp_path, monkeypatch)
            program = TrainingProgram("real")
            for method in (M.NEAT, M.HYBRID, M.GRU, M.HYBRID):
                program.m_add({"singing": ProgramStep(method, 0.1)})
            program.m_add({"joined": ProgramStep(M.GRU, 0.1), "small": ProgramStep(M.HYBRID, 0.1)})
            folder = special.m_plan(program)
            for kind, part in Joined.c_Parts(tmp_path).items():
                if kind != VoiceKind.SINGING:
                    name = "noise" if kind == VoiceKind.NONE else kind.name.lower()
                    self.c_Best(folder, name, part)
            for number, steps in enumerate(program.m_stages(), 1):
                for column, step in steps:
                    home = StepFolder.s_Of(folder, column, number)
                    home.m_order(step)
                    assert SpecialistRound.s_Work(home.m_path, tmp_path) == 0, (column, number)
                    assert home.m_done() is not None, (column, number)
                    if column == "singing":
                        made = EvolutionRunFolder(folder / column).m_read_genome()
                        assert LayerDepthBuilder.s_Driven(made) == [0], "still one answer"
                        assert MethodHandover.s_Times(folder / column) == (800.0,)
            assert (folder / "singing/stage4-1/champion.pt").is_file(), "the GRU teaches HYBRID"
            assert special.m_is_complete()
            rows = special.m_rows()[-1]
            assert rows["joined"]["right"] and rows["small"]["right"]
            assert MethodHandover.s_Times(folder / "small/stage5-1") == (800.0,)
            assert rows["small"]["size"]["links"] <= rows["joined"]["size"]["links"]
            assert StepFolder.s_Json(folder / "singing/exam.json")
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()
