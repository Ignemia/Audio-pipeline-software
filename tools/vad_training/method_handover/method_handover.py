"""Passes the network of a sound from step to step, whatever method comes next."""

import copy
import shutil
from pathlib import Path
from typing import Any

from src.dsp_core import VoiceKind
from tools.app_log import AppLog
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.enums import TrainingMethod
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.network_simplifier import NetworkSimplifier
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.specialist_founder import SpecialistFounder
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_rating import TrainingRating


class MethodHandover:
    """Every step ends with a small evolved network, so any method can follow any other.

    The best one of a sound lies in the sound's own folder. A step that ends worse does not
    replace it. Rounds from before there were programs keep theirs in the same place.
    """

    MODEL: str = "best_model.json"
    GRU_MODEL: str = "best_model.pt"
    HEARS_LEAST: float = 0.5  # of its own sound, or a network never beats one that hears it

    def __init__(self, folder: StepFolder) -> None:
        """Bind the step that begins or ends."""
        try:
            self.__m_folder: StepFolder = folder
            self.__m_sound: Path = folder.m_path.parent
        except Exception as exc:
            raise RuntimeError("Failed to initialize MethodHandover") from exc
        finally:
            pass

    @staticmethod
    def s_Hears(facts: dict[str, Any]) -> bool:
        """Tell whether a network hears half of its own sound; without that test it does.

        Refusing everything brings many points, so a network that never opens would beat
        working ones.
        """
        try:
            own = facts.get("open_speech")
            return own is None or float(own) >= MethodHandover.HEARS_LEAST
        except (TypeError, ValueError) as exc:
            raise ValueError(f"these are not the facts of a network: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Kind(sound: str) -> VoiceKind:
        """Return what a column recognises."""
        try:
            if sound == TrainingProgram.SOUNDS[-1]:
                return VoiceKind.NONE
            return VoiceKind[sound.upper()]
        except KeyError as exc:
            raise ValueError(f"there is no specialist for '{sound}'") from exc
        finally:
            pass

    @staticmethod
    def s_Find(round_folder: Path, sound: str) -> Path | None:
        """Return where the best network of a sound lies: this round's, else the newest before."""
        try:
            def Number(path: Path) -> int:
                """Return the round's number."""
                digits = path.name.removeprefix("round")
                return int(digits) if digits.isdigit() else 0

            now, root = Path(round_folder), Path(round_folder).parent
            rounds = [path for path in root.glob("round*") if 0 < Number(path) <= Number(now)]
            for path in sorted(rounds, key=Number, reverse=True):
                if (path / sound / EvolutionRunFolder.FRONT_RUNNER).is_file():
                    return path / sound
            return None
        except OSError as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    @staticmethod
    def s_Times(folder: Path) -> tuple[float, ...]:
        """Return how far the network in a folder looks back."""
        try:
            model = StepFolder.s_Json(Path(folder) / MethodHandover.MODEL) or {}
            network = model.get("networks", {}).get("main", {})
            return tuple(float(time) for time in network.get("lookback_ms", ()))
        except (AttributeError, TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, ())
        finally:
            pass

    @staticmethod
    def s_Fit(genome: Any) -> Any:
        """Return a copy that hears no more than this process's networks do."""
        try:
            made = copy.deepcopy(genome)
            for ends in [ends for ends in made.connections if ends[0] < -NetworkShape.s_Inputs()]:
                del made.connections[ends]
            NetworkSimplifier.s_DropUnheard(made)
            made.fitness = None
            return made
        except Exception as exc:
            raise ValueError(f"the network does not fit: {exc}") from exc
        finally:
            pass

    def m_is_alone(self) -> bool:
        """Return whether nothing of the normal rounds may come in: after a start from nothing."""
        try:
            home = self.__m_folder
            return home.m_column in StepFolder.s_Anew(home.m_round) or (
                not StudioSettings(home.m_root).m_get(StudioSettings.NORMAL))
        except Exception:
            raise
        finally:
            pass

    def m_start(self, step: ProgramStep, store: EvolutionRunStore) -> tuple[Any, str]:
        """Return the network to start from and where it comes from; None: from nothing.

        Without a network for this sound, or when the step begins afresh, it is cut from the best
        network of the normal rounds. NEAT needs none: after a new start it gets only random ones.
        """
        try:
            found = None if step.m_fresh else self.s_Find(
                self.__m_folder.m_round, self.__m_folder.m_column
            )
            if found is not None:
                genome = EvolutionRunFolder(found).m_read_genome()
                if genome is not None:
                    return self.s_Fit(genome), found.parent.name
            if self.m_is_alone() and step.m_method == TrainingMethod.NEAT:
                return None, "random networks"
            leader = ChampionSeeder(store).m_find("evolved")
            if leader is None:
                return None, "nothing"
            source = Path(leader["file"])
            best = EvolutionRunFolder(source.parent).m_read_file(source.name)
            kind = self.s_Kind(self.__m_folder.m_column)
            return SpecialistFounder.s_Make(best, kind), str(leader["name"])
        except Exception as exc:
            raise ValueError(f"no network to start from: {exc}") from exc
        finally:
            pass

    def m_teacher(self) -> Path | None:
        """Return the newest GRU that an earlier step of this program made for the sound."""
        try:
            own = self.__m_folder
            for folder in reversed(StepFolder.s_All(own.m_round, own.m_column)):
                if (folder.m_stage, folder.m_turn) >= (own.m_stage, own.m_turn):
                    continue
                if folder.m_done() and (folder.m_path / self.GRU_MODEL).is_file():
                    return folder.m_path
            return None
        except Exception:
            raise
        finally:
            pass

    def m_best(self) -> dict[str, Any]:
        """Return the facts about the best network of this program so far; empty without one."""
        try:
            return EvolutionRunFolder(self.__m_sound).m_read_status().get("facts") or {}
        except Exception as exc:
            return AppLog.s_Handled(exc, {})
        finally:
            pass

    def m_keep(self, made: Path, rule: TrainingRating) -> bool:
        """Make the network in a folder the best one of its sound, if it is; True then.

        Better is what hears its own sound (s_Hears), then what reaches all goals of this step,
        then what has more points for them. Without goals for the sound and what to refuse:
        what misses less, then what the rule rates higher.
        """
        try:
            link, before = EvolutionRunFolder(made), self.m_best()
            facts = link.m_read_status().get("facts") or {}
            if not facts or not (made / link.FRONT_RUNNER).is_file():
                return False
            goals = self.__m_folder.m_planned().m_goals

            def Worth(known: dict[str, Any]) -> tuple[bool, float, float]:
                """Return a pair that is larger for a better network."""
                missing = goals.m_missing(
                    StepGoals.s_Values(known, price=rule.m_extras.m_price))
                away = float(bool(missing)) if rule.m_has_goals() else sum(missing.values())
                return MethodHandover.s_Hears(known), -away, rule.m_rate(known)

            if before and Worth(facts) <= Worth(before):
                return False
            self.__m_sound.mkdir(parents=True, exist_ok=True)
            for name in (self.MODEL, link.FRONT_RUNNER):
                partial = self.__m_sound / f"{name}.new"
                shutil.copyfile(made / name, partial)
                link.s_Swap(partial, self.__m_sound / name)
            EvolutionRunFolder(self.__m_sound).m_write_status(
                state="finished", kind="hybrid", facts=facts,
                step=next((path.name for path in (made, *made.parents)
                           if path.parent == self.__m_sound), self.__m_folder.m_path.name),
            )
            return True
        except Exception as exc:
            raise ValueError(f"the result cannot be handed on: {exc}") from exc
        finally:
            pass
