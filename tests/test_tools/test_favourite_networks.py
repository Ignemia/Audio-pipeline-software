"""The networks that the user likes, for each sound of the specialists."""

import copy
from pathlib import Path
from typing import Any

import pytest

from src.dsp_core import VoiceKind
from tests.test_tools.test_specialist_joiner import TestSpecialistJoiner as Joined
from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_run_folder import EvolutionRunFolder as Link
from tools.vad_training.favourite_networks import FavouriteNetworks
from tools.vad_training.legacy_models import LegacyModels
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.network_restart import NetworkRestart
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_history import PopulationHistory
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.smaller_round import SmallerRound
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_settings import TrainingSettings


class TestFavouriteNetworks:
    """A favourite counts in every round until it is taken back."""

    @staticmethod
    def c_Home(root: Path, step: ProgramStep, turn: int = 1) -> StepFolder:
        """Order a training of speech in the first program."""
        try:
            program = TrainingProgram("one").m_add({"speech": step})
            StepFolder.s_Store(root / "round1" / StepFolder.PROGRAM, program.m_to_dict())
            home = StepFolder.s_Of(root / "round1", "speech", 1, turn)
            home.m_order(step)
            return home
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Told(home: StepFolder) -> list[tuple[str, str]]:
        """Return the commands that wait for a training, with the mark of the network."""
        try:
            return [(command, getattr(payload, "m_mark", payload))
                    for command, payload in Link(home.m_path).m_take_commands()]
        except Exception:
            raise
        finally:
            pass

    def test_told_at_once_and_in_every_round(self, tmp_path: Path) -> None:
        """The running training hears of it, the next ones get it when they begin."""
        try:
            store, root = FavouriteNetworks(tmp_path), tmp_path / "round1"
            home = self.c_Home(tmp_path, ProgramStep(M.NEAT, 1.0))
            liked = LikedNetwork(Joined.c_Parts(tmp_path)[VoiceKind.SPEECH], "a \u00b7 its best")
            assert store.m_like("speech", liked, root) and not store.m_marks("whisper")
            assert self.c_Told(home) == [(Link.LIKE, liked.m_mark)]
            assert [one.m_mark for one in store.m_all("speech")] == [liked.m_mark]
            home.m_finish()
            assert not store.m_like("speech", liked, root), "nothing trains"
            for step, count in ((ProgramStep(M.HYBRID, 1.0), 1), (ProgramStep(M.GRU, 1.0), 0),
                                (ProgramStep(M.NEAT, 1.0, m_fresh=True), 0),
                                (SmallerRound.s_Step(ProgramStep(M.NEAT, 1.0)), 0)):
                turn = len(StepFolder.s_All(root, "speech")) + 1
                later = self.c_Home(tmp_path, step, turn)
                assert store.m_deliver(later) == count, step
                assert self.c_Told(later) == [(Link.LIKE, liked.m_mark)] * count
        except Exception:
            raise
        finally:
            pass

    def test_taken_back(self, tmp_path: Path) -> None:
        """The training is told, also a stopped one that goes on later; liking again helps."""
        try:
            store, root = FavouriteNetworks(tmp_path), tmp_path / "round1"
            home = self.c_Home(tmp_path, ProgramStep(M.NEAT, 1.0))
            liked = LikedNetwork(Joined.c_Parts(tmp_path)[VoiceKind.SPEECH], "a")
            store.m_like("speech", liked, root)
            self.c_Told(home)
            assert store.m_forget("speech", liked.m_mark, root) and not store.m_all("speech")
            assert not store.m_forget("speech", liked.m_mark, root)
            assert self.c_Told(home) == [(Link.FORGET, liked.m_mark)]
            assert store.m_deliver(home) == 0
            assert self.c_Told(home) == [(Link.FORGET, liked.m_mark)]
            store.m_like("speech", liked, root)
            self.c_Told(home)
            assert store.m_deliver(home) == 1
            assert self.c_Told(home) == [(Link.LIKE, liked.m_mark)]
        except Exception:
            raise
        finally:
            pass

    def test_one_that_hears_more_waits(self, tmp_path: Path) -> None:
        """A running training does not get inputs it has no sound for; the next one fits it."""
        try:
            home = self.c_Home(tmp_path, ProgramStep(M.NEAT, 1.0))
            genome = copy.deepcopy(Joined.c_Parts(tmp_path)[VoiceKind.SPEECH])
            ends, link = next(iter(genome.connections.items()))
            far = copy.deepcopy(link)
            far.key = (-5000, ends[1])
            genome.connections[far.key] = far
            store = FavouriteNetworks(tmp_path)
            assert not store.m_like("speech", LikedNetwork(genome, "a"), home.m_round)
            assert not self.c_Told(home) and store.m_deliver(home) == 1
            (_, payload), = Link(home.m_path).m_take_commands()
            assert far.key not in payload.m_genome.connections
            assert payload.m_mark == LikedNetwork.s_Mark(genome), "it can still be taken back"
        except Exception:
            raise
        finally:
            pass

    def test_goes_with_a_start_over(self, tmp_path: Path) -> None:
        """A sound that starts from nothing must not get its old networks back this way."""
        try:
            home, store = self.c_Home(tmp_path, ProgramStep()), FavouriteNetworks(tmp_path)
            genome, restart = Joined.c_Parts(tmp_path)[VoiceKind.SPEECH], NetworkRestart(tmp_path)
            for sound in ("speech", "whisper"):
                store.m_like(sound, LikedNetwork(genome, "a"), None)
            restart.m_ask("speech")
            assert restart.m_finish(home.m_round)
            assert not store.m_all("speech") and len(store.m_all("whisper")) == 1
            assert list((tmp_path / "legacy").glob("*/favourites/speech/*.pkl"))
            assert LegacyModels(tmp_path).m_put_away() and not store.m_all("whisper")
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("method", [M.NEAT, M.HYBRID])
    def test_breeds_in_a_real_training(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, method: M
    ) -> None:
        """It is in the population with children of its own."""
        try:
            pytest.importorskip("neat")
            pytest.importorskip("torch")
            special = Rounds.c_Quick(tmp_path, monkeypatch)
            plan = TrainingSettings.s_Load(special.m_root.parent, method.value)
            plan.m_change({"liked_keep": 100_000})  # these generations take no time
            plan.m_save(special.m_root.parent)
            program = TrainingProgram("real").m_add({"speech": ProgramStep(method, 0.4)})
            home = StepFolder.s_Of(special.m_plan(program), "speech", 1)
            home.m_order(program.m_rows[0]["speech"])
            liked = LikedNetwork(Joined.c_Parts(tmp_path)[VoiceKind.SPEECH], "a")
            FavouriteNetworks(special.m_root).m_like("speech", liked, None)
            assert SpecialistRound.s_Work(home.m_path, tmp_path) == 0
            status = Link(home.m_path).m_read_status()
            assert status["liked"]["networks"] == 1 and status["liked"]["family"] > 1, status
            history = PopulationHistory(home.m_path)
            history.m_update()
            marks = history.m_rows["mark"].astype(int)
            assert ((marks & PopulationLog.LIKED) > 0).sum() > 1
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    def test_in_the_window(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Like the drawn network, find it in the list, look at it again, take it back."""
        try:
            runs = Studio.c_Runs(tmp_path)
            store = FavouriteNetworks(runs / "specialists")

            def Visit(app: Any, page: Any) -> None:
                """Whisper trains in stage 2."""
                like, lists = Studio.c_Part(page, "like"), Studio.c_Part(page, "lists")
                title = Studio.c_Part(page, "drawing").m_title
                home = StepFolder.s_Of(runs / "specialists/round1", "whisper", 2)
                assert page.m_open("whisper") and like.m_button.winfo_manager()
                name = title.cget("text")
                assert like.m_button.cget("text") == like.LIKE
                assert like.m_press() and like.m_button.cget("text") == like.LIKED
                assert [command for command, _ in self.c_Told(home)] == [Link.LIKE]
                assert like.m_text.cget("text") == like.NEXT, "the round's process is not there"
                assert page.m_refresh() and like.m_button.cget("text") == like.LIKED
                table = lists.m_favourites.m_list.m_table
                assert lists.m_turn(lists.FAVOURITES) and len(table.get_children()) == 1
                assert page.m_turn(page.POPULATION)
                table.selection_set(table.get_children()[0])
                app.m_window.update()
                assert title.cget("text") == name, "it is drawn"
                assert "favourite" in lists.m_facts.cget("text")
                assert Studio.c_Part(page, "switch").get() == ""
                assert like.m_press() and not table.get_children()
                assert like.m_text.cget("text") == like.BACK and not store.m_marks("whisper")
                assert [command for command, _ in self.c_Told(home)] == [Link.FORGET]
                assert page.m_whose(page.RUNNER) and like.m_button.cget("text") == like.LIKE
                assert page.m_open("joined") and not like.m_button.winfo_manager()

            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.MODELS)
        except Exception:
            raise
        finally:
            pass
