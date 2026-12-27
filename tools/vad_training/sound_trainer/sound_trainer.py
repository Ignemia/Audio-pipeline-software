"""The process of one step for one sound: start network, training, handing on."""

import pickle
from pathlib import Path
from typing import Any

from src.dsp_core import ServiceResult, StatusCode, VoiceKind
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.champion_translator import ChampionTranslator
from tools.vad_training.enums import TrainingMethod
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.favourite_networks import FavouriteNetworks
from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
from tools.vad_training.gru_converter import GruConverter
from tools.vad_training.gru_generation_trainer import GruGenerationTrainer
from tools.vad_training.gru_stack import GruStack
from tools.vad_training.hybrid_trainer import HybridTrainer
from tools.vad_training.kept_winners import KeptWinners
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.smaller_round import SmallerRound
from tools.vad_training.specialist_feature_store import SpecialistFeatureStore
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.winner_archive import WinnerArchive


class SoundTrainer:
    """NEAT and HYBRID train the network itself. A GRU step trains a GRU made from it and then
    copies that into a small network again; the GRU stays and teaches the HYBRID steps after it.

    A stopped step goes on where it was. For a GRU that means: a new run from its best version,
    for the time that is left.
    """

    FOUNDER: str = "founder.pkl"
    SMALL: str = "small"  # inside a GRU step: the network copied from it
    EARLIER: str = "earlier"  # inside a step: what a stopped attempt left
    COPY_SHARE: float = 0.25  # of a GRU step's time, for that copy
    GRU_LAYERS: int = 2  # what an evolved network becomes
    LEAST_MINUTES: float = 0.5

    def __init__(self, store: EvolutionRunStore, data_dir: Path, folder: StepFolder) -> None:
        """Bind the normal runs with their settings, the scenes and the step."""
        try:
            self.__m_store: EvolutionRunStore = store
            self.__m_folder: StepFolder = folder
            self.__m_path: Path = folder.m_path
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(folder.m_path)
            self.__m_handover: MethodHandover = MethodHandover(folder)
            program = StepFolder.s_Program(folder.m_round)
            step = folder.m_step()
            if program is None or step is None:
                raise ValueError(f"nothing was ordered in {folder.m_path}")
            self.__m_program: TrainingProgram = program
            self.__m_step: ProgramStep = step
            sound = program.m_sounds[folder.m_column]
            self.__m_scenes: SpecialistFeatureStore = SpecialistFeatureStore(
                Path(data_dir) / "features", MethodHandover.s_Kind(folder.m_column),
                sound.m_times(), sound.m_apart,
                StudioSettings(folder.m_root).m_mix(folder.m_column),
            )
            self.__m_rule: TrainingRating = StageRule.s_Of(folder)
            self.__m_gru_rule: TrainingRating = StageRule.s_Of(folder, StudioSettings.GRU)
            NetworkShape.s_Use(sound.m_times(), single=True)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SoundTrainer: {exc}") from exc
        finally:
            pass

    def m_work(self) -> ServiceResult[str]:
        """Train; the result is an empty path when the step was stopped before its end."""
        try:
            self.__m_judge_again()
            self.__m_rule.m_save(self.__m_path)
            StudioSettings(self.__m_folder.m_root).m_mark(self.__m_path)
            work = {
                TrainingMethod.NEAT: self.__m_neat, TrainingMethod.HYBRID: self.__m_hybrid,
                TrainingMethod.GRU: self.__m_gru,
            }[self.__m_step.m_method]
            FavouriteNetworks(self.__m_folder.m_root).m_deliver(self.__m_folder)
            made = work()
            if made is None:
                return ServiceResult.s_Ok("", "stopped")
            better = self.__m_handover.m_keep(made, self.__m_rule)
            facts = EvolutionRunFolder(made).m_read_status().get("facts") or {}
            right = TrainingRating.s_Opening(facts)
            self.__m_folder.m_finish(right=right, better=better)
            return ServiceResult.s_Ok(str(made), f"right in {right:.1%}, "
                                      f"{'the best so far' if better else 'not better'}")
        except Exception as exc:
            self.__m_link.m_write_status(state="failed")
            return ServiceResult.s_Err(f"{self.__m_folder.m_column} failed: {exc}",
                                       StatusCode.ERROR)
        finally:
            pass

    def __m_judge_again(self) -> bool:
        """When a step goes on under another rule, find the best of what it has kept."""
        try:
            if (self.__m_step.m_method == TrainingMethod.GRU  # it begins anew from its best one
                    or not (self.__m_path / TrainingRating.FILE).is_file()
                    or TrainingRating.s_Load(self.__m_path).m_to_dict()
                    == self.__m_rule.m_to_dict()):
                return False
            return KeptWinners(self.__m_scenes, self.__m_path).m_judge(self.__m_rule) > 0
        except Exception:
            raise
        finally:
            pass

    def __m_settle(self, result: ServiceResult[str]) -> bool:
        """True when a trainer reached its end, False when it was stopped; raises its errors."""
        try:
            state = self.__m_link.m_read_status().get("state")
            if result.m_is_err() and state != "stopped":
                raise ValueError(result.m_get_message())
            print(result.m_get_message(), flush=True)
            return state == "finished"
        except Exception:
            raise
        finally:
            pass

    def __m_plan(self, kind: str, **more: float) -> TrainingSettings:
        """Return the user's settings for a method with this step's time."""
        try:
            plan = TrainingSettings.s_Load(self.__m_folder.m_root, kind)
            plan.m_change({"minutes": self.__m_step.m_minutes, **more})
            return plan
        except Exception:
            raise
        finally:
            pass

    def __m_begin(self) -> Any:
        """Return the start network of a new step, and say where it comes from."""
        try:
            genome, source = self.__m_handover.m_start(self.__m_step, self.__m_store)
            print(f"{self.__m_folder.m_column} starts from {source}", flush=True)
            return genome
        except Exception:
            raise
        finally:
            pass

    def __m_neat(self) -> Path | None:
        """Evolve from the best networks of all generations; a fresh step has only random ones."""
        try:
            checkpoint = self.__m_link.m_find_checkpoint()
            if not checkpoint:
                self.__m_put_aside()
                self.__m_plan("neat", generations=0).m_save(self.__m_path)
                parents = RoundParents()
                if not self.__m_step.m_fresh:
                    parents.m_best, root = self.__m_begin(), self.__m_folder.m_root
                    archive = WinnerArchive(root, self.__m_folder.m_column)
                    count = archive.m_collect()
                    if (MethodHandover.s_Kind(self.__m_folder.m_column) == VoiceKind.NONE
                            and not self.__m_handover.m_is_alone()):
                        count += archive.m_cut(self.__m_store.m_root)
                    parents.m_archive = archive if count else None
                parents.m_save(self.__m_path)
            trainer = FormantNeatTrainer(self.__m_scenes, self.__m_path, checkpoint=checkpoint)
            done = trainer.m_evolve(self.__m_folder.m_seed())
            return self.__m_path if self.__m_settle(done) else None
        except Exception:
            raise
        finally:
            pass

    def __m_hybrid(self) -> Path | None:
        """Breed and train, with the newest GRU of this sound as a teacher when there is one."""
        try:
            founder = self.__m_path / self.FOUNDER
            if not founder.is_file():
                teacher = self.__m_handover.m_teacher()
                more = {} if teacher else {"imitation": 0.0}
                more.update(SmallerRound.CHANGES if self.__m_step.m_smaller else {})
                self.__m_plan("hybrid", generations=0, **more).m_save(self.__m_path)
                if teacher is not None:
                    source = teacher / MethodHandover.GRU_MODEL
                    EvolutionRunFolder.s_Write(self.__m_path / ChampionSeeder.GRU,
                                               source.read_bytes())
                genome = self.__m_begin()
                if genome is None:
                    raise ValueError("HYBRID needs a network to start from: train NEAT first")
                EvolutionRunFolder.s_Write(founder, pickle.dumps(genome))
            smaller = SmallerRound(
                self.__m_folder, self.__m_rule, self.__m_handover.m_best()
            ) if self.__m_step.m_smaller else None
            while True:
                rule = None if smaller is None else smaller.m_rule
                trainer = HybridTrainer(self.__m_scenes, self.__m_path, rule)
                if not self.__m_settle(trainer.m_evolve(self.__m_folder.m_seed(), str(founder))):
                    return None
                if smaller is None or not smaller.m_goes_on():
                    return self.__m_path
        except Exception:
            raise
        finally:
            pass

    def __m_gru(self) -> Path | None:
        """Train a GRU, then copy it into a small network."""
        try:
            torch, minutes = TorchModuleHost().m_require("torch"), self.__m_step.m_minutes
            own, copying = self.__m_path / MethodHandover.GRU_MODEL, minutes * self.COPY_SHARE
            small = self.__m_path / self.SMALL
            if self.__m_link.m_read_status().get("state") != "finished" or not own.is_file():
                used = self.__m_put_aside()
                self.__m_gru_rule.m_save(self.__m_path)  # its small copy has the stage's
                left = max(self.LEAST_MINUTES, minutes - copying - used / 60.0)
                values = self.__m_gru_start(torch)
                units = 0 if values is None else max(GruStack.s_Widths(values))
                plan = self.__m_plan("gru")
                plan.m_change({
                    "minutes": left, "layers": self.GRU_LAYERS, "networks": 0, "units_2": 0,
                    "units": max(units, plan.m_get("units")),
                })
                plan.m_save(self.__m_path)
                if values is not None:
                    torch.save(values, self.__m_path / ChampionSeeder.GRU)
                trainer = GruGenerationTrainer(self.__m_scenes, [self.__m_path], 1, "", left)
                if not self.__m_settle(trainer.m_train()):
                    return None
            small.mkdir(exist_ok=True)
            self.__m_rule = StageRule.s_Of(self.__m_folder)  # changed while the GRU trained?
            self.__m_rule.m_save(small)
            sizes = SpecialistRule.s_Sizes(self.__m_rule, RoundClock(
                EvolutionRunStore(self.__m_folder.m_root)
            ).m_get())
            made = ChampionTranslator(self.__m_scenes).m_translate(
                str(own), small, max(self.LEAST_MINUTES, copying), sizes
            )
            if made.m_is_err():
                if EvolutionRunFolder(small).m_read_status().get("state") == "stopped":
                    return None
                raise ValueError(made.m_get_message())
            print(made.m_get_message(), flush=True)
            return small
        except Exception:
            raise
        finally:
            pass

    def __m_gru_start(self, torch: Any) -> dict[str, Any] | None:
        """Return the GRU to go on with: a stopped attempt's, the last one's, or the network's.

        The last GRU is taken only when it is still better than the best network.
        """
        try:
            attempts = sorted(self.__m_path.glob(f"{self.EARLIER}*/{MethodHandover.GRU_MODEL}"))
            teacher = self.__m_handover.m_teacher()
            if attempts:
                source = attempts[-1]
            elif self.__m_step.m_fresh:
                return None
            else:
                source = teacher / MethodHandover.GRU_MODEL if teacher else None
                if teacher is not None:
                    facts = EvolutionRunFolder(teacher).m_read_status().get("facts") or {}
                    known = self.__m_rule.m_quality(self.__m_handover.m_best())
                    source = source if self.__m_rule.m_quality(facts) > known else None
            if source is not None:
                return dict(torch.load(source, weights_only=False, map_location="cpu"))
            genome = self.__m_begin()
            return None if genome is None else GruConverter.s_FromEvolved(torch, genome)
        except Exception:
            raise
        finally:
            pass

    def __m_put_aside(self) -> float:
        """Move an attempt that cannot go on into a folder of its own; returns its seconds."""
        try:
            used = sum(
                float(EvolutionRunFolder(folder).m_read_status().get("trained_seconds", 0.0))
                for folder in self.__m_path.glob(f"{self.EARLIER}*")
            )
            if not (self.__m_path / EvolutionRunStore.HISTORY_FILE).is_file():
                return used
            used += float(self.__m_link.m_read_status().get("trained_seconds", 0.0))
            number = len(list(self.__m_path.glob(f"{self.EARLIER}*"))) + 1
            aside = self.__m_path / f"{self.EARLIER}{number}"
            aside.mkdir()
            for path in list(self.__m_path.iterdir()):
                if path.is_file() and path.name != StepFolder.STEP:
                    path.replace(aside / path.name)
            self.__m_rule.m_save(self.__m_path)
            return used
        except Exception as exc:
            raise ValueError(f"the stopped attempt cannot be put aside: {exc}") from exc
        finally:
            pass
