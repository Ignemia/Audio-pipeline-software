"""The process of a step for the whole network: joining the four, or making the result smaller."""

import json
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode, VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.enums import TrainingMethod
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_gradient_trainer.utils import Formant_Store_Evolved
from tools.vad_training.formant_tensor_data import FormantTensorData
from tools.vad_training.gru_converter import GruConverter
from tools.vad_training.gru_generation_trainer import GruGenerationTrainer
from tools.vad_training.gru_player import GruPlayer
from tools.vad_training.gru_stack import GruStack
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.run_activity import RunActivity
from tools.vad_training.scene_mix import SceneMix
from tools.vad_training.specialist_exam import SpecialistExam
from tools.vad_training.specialist_joiner import SpecialistJoiner
from tools.vad_training.specialist_readout import SpecialistReadout
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.specialist_slimmer import SpecialistSlimmer
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class NetworkAssembler:
    """Joining keeps every part as it was. With GRU a copy of the joined network trains on as a
    GRU, which has no place for the fixed wiring that lets a voice override noise. So it is only
    the teacher when the joined network gets smaller, and only when it is better than that.
    """

    EXAM: str = "exam.json"
    GRU: str = "gru"  # inside a joined step
    GRU_LAYERS: int = 2
    FIT_SCENES: int = 1024

    def __init__(self, store: EvolutionRunStore, data_dir: Path, folder: StepFolder) -> None:
        """Bind the normal runs with their rule and settings, the scenes and the step."""
        try:
            self.__m_store: EvolutionRunStore = store
            self.__m_scenes: Path = Path(data_dir) / "features"
            self.__m_folder: StepFolder = folder
            self.__m_mix: SceneMix = StudioSettings(folder.m_root).m_mix(StudioSettings.WHOLE)
            self.__m_rule: TrainingRating = StageRule.s_Whole(folder.m_root)
            program, step = StepFolder.s_Program(folder.m_round), folder.m_step()
            if program is None or step is None:
                raise ValueError(f"nothing was ordered in {folder.m_path}")
            self.__m_program: TrainingProgram = program
            self.__m_step: ProgramStep = step
            self.__m_torch: Any = TorchModuleHost().m_require("torch")
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize NetworkAssembler: {exc}") from exc
        finally:
            pass

    def m_work(self) -> ServiceResult[str]:
        """Do the step; the result is an empty path when it was stopped before its end."""
        folder = self.__m_folder
        try:
            joining = folder.m_column == TrainingProgram.JOINED
            done = self.__m_join() if joining else self.__m_shrink()
            if not done:
                return ServiceResult.s_Ok("", "stopped")
            status = EvolutionRunFolder(folder.m_path).m_read_status()
            folder.m_finish(facts=status.get("facts") or {},
                            rating=self.__m_rule.m_rate(status.get("facts") or {}),
                            size=status.get("share"), joined=status.get("joined"))
            return ServiceResult.s_Ok(str(folder.m_path), "joined" if joining else "made smaller")
        except Exception as exc:
            AppLog.s_Failed(exc)
            EvolutionRunFolder(folder.m_path).m_write_status(state="failed")
            return ServiceResult.s_Err(f"{folder.m_column} failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_load(self, times: tuple[float, ...]) -> FormantTensorData:
        """Return the usual scenes with all the lookback inputs that the network needs."""
        try:
            NetworkShape.s_Use(times)
            store = FormantFeatureStore(self.__m_scenes, lookback_ms=times, mix=self.__m_mix)
            return FormantTensorData(store, self.__m_torch, near=False)
        except Exception:
            raise
        finally:
            pass

    def __m_join(self) -> bool:
        """Join the best four, then train the GRU copy when the step asks for it."""
        try:
            RunActivity.s_Say("joining the four networks")
            path = self.__m_folder.m_path
            homes = {}
            for sound in TrainingProgram.SOUNDS:
                home = MethodHandover.s_Find(self.__m_folder.m_round, sound)
                if home is None:
                    raise ValueError(f"no network yet for {sound}")
                homes[MethodHandover.s_Kind(sound)] = home
            times = {kind: MethodHandover.s_Times(home) for kind, home in homes.items()}
            every = SpecialistJoiner.s_Lookback(times)
            joined = EvolutionRunFolder(path).m_read_genome()
            if joined is None:
                joined = self.__m_put_together(self.__m_load(every), homes, times)
            if self.__m_step.m_method != TrainingMethod.GRU or self.__m_comes_again():
                return True
            NetworkShape.s_Use(every)
            return self.__m_train_gru(joined, FormantFeatureStore(
                self.__m_scenes, lookback_ms=every, mix=self.__m_mix
            ))
        except Exception:
            raise
        finally:
            pass

    def __m_comes_again(self) -> bool:
        """True when the joined network misses its goals and the sounds train again: no GRU yet."""
        try:
            step, folder = self.__m_folder.m_planned(), self.__m_folder
            facts = EvolutionRunFolder(folder.m_path).m_read_status().get("facts") or {}
            values = StepGoals.s_Values(facts, self.__m_rule.m_rate(facts))
            if not step.m_goals.m_missing(values) or 0 < step.m_most <= folder.m_turn:
                return False
            print(f"not there yet: {step.m_goals.m_words(values)}", flush=True)
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Heard(times: tuple[float, ...], every: tuple[float, ...]) -> list[int]:
        """Return which of the joined network's inputs a specialist with these times hears."""
        try:
            bands, heard = N.INPUT_COUNT, list(range(N.INPUT_COUNT))
            for time in times:
                first = bands * (1 + 2 * every.index(time))
                heard += range(first, first + 2 * bands)
            return heard
        except Exception as exc:
            raise ValueError(f"no inputs for {times}: {exc}") from exc
        finally:
            pass

    def __m_answers(
        self, data: FormantTensorData, parts: dict[VoiceKind, Any],
        times: dict[VoiceKind, tuple[float, ...]], split: str,
    ) -> np.ndarray:
        """Return every specialist's outputs: (4, scenes, hops, outputs) by VoiceKind."""
        try:
            every, answers = SpecialistJoiner.s_Lookback(times), []
            features = data.m_get(split)[0][: self.FIT_SCENES].to(data.m_device).float()
            for kind in VoiceKind:
                heard = features[..., self.s_Heard(times[kind], every)]
                network = EvolvedTorchNetwork(
                    self.__m_torch, [parts[kind]], heard.shape[-1], data.m_device
                )
                with self.__m_torch.no_grad():
                    answers.append(network.m_forward(heard)[0].cpu().numpy())
            return np.stack(answers)
        except Exception:
            raise
        finally:
            pass

    def __m_put_together(
        self, data: FormantTensorData, homes: dict[VoiceKind, Path],
        times: dict[VoiceKind, tuple[float, ...]],
    ) -> Any:
        """Examine the four, find how their answers count, and store the complete network."""
        try:
            path, parts = self.__m_folder.m_path, {
                kind: EvolutionRunFolder(home).m_read_genome() for kind, home in homes.items()
            }
            labels = data.m_get("dev")[1].cpu().numpy()[: self.FIT_SCENES]
            for sound, outputs in zip(VoiceKind, self.__m_answers(data, parts, times, "dev"),
                                      strict=True):
                name = self.s_Name(sound)
                plan = self.__m_program.m_sounds[name]
                rule = SpecialistRule.s_Make(self.__m_rule, plan.m_own, plan.m_others)
                exam = SpecialistExam.s_Measure(outputs, labels, sound, rule, plan.m_apart)
                StepFolder.s_Store(self.__m_folder.m_round / name / self.EXAM, exam)
                print(f"{name}: {exam['right'] or 0.0:.1%} right", flush=True)
            _, kinds, targets = (part[: self.FIT_SCENES].cpu().numpy()
                                 for part in data.m_get("train"))
            answers = self.__m_answers(data, parts, times, "train")
            setting = SpecialistReadout.s_Fit(
                np.moveaxis(answers[..., N.OPEN], 0, -1), kinds, targets, self.__m_rule,
                self.__m_program.m_sure,
            )
            wanted = data.m_get("train")[2].cpu().numpy()
            known = np.isfinite(wanted)
            bands = np.where(known, wanted, 0.0).sum(axis=0) / np.maximum(1, known.sum(axis=0))
            joined = SpecialistJoiner.s_Join(parts, setting, bands, times)
            slimmer = SpecialistSlimmer(self.__m_torch, data, self.__m_rule, path)
            facts = {**slimmer.m_measure([joined])[0], **Population_Size(joined)}
            loss, opening = 1.0 - self.__m_rule.m_quality(facts), TrainingRating.s_Opening(facts)
            depth = LayerDepthBuilder.s_Depth(joined)
            note = {"kind": "hybrid", "dev_auc": opening, "hidden_layers": depth}
            Formant_Store_Evolved(path, joined, data.m_scale, loss, note)
            record = {"generation": 0, "best_dev_loss": loss, "dev_loss": loss, "dev_auc": opening,
                      "nodes": len(joined.nodes), "links": facts["links"], "layers": depth,
                      "batch_loss": loss, "seconds": 0.0, "liked": False}
            history = path / EvolutionRunStore.HISTORY_FILE
            EvolutionRunFolder.s_Write(history, (json.dumps(record) + "\n").encode("utf-8"))
            EvolutionRunFolder(path).m_write_status(
                state="finished", kind="hybrid", facts=facts, setting=setting
            )
            print(f"joined: {facts['neurons']} neurons, {facts['links']} links, rating "
                  f"{self.__m_rule.m_rate(facts):.4f}", flush=True)
            return joined
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Name(kind: VoiceKind) -> str:
        """Return the column of a kind of voice."""
        try:
            noise = TrainingProgram.SOUNDS[-1]
            return noise if kind == VoiceKind.NONE else VoiceKind(kind).name.lower()
        except Exception:
            raise
        finally:
            pass

    def __m_train_gru(self, joined: Any, scenes: FormantFeatureStore) -> bool:
        """Train a GRU that begins as a copy of the joined network; False after a stop."""
        try:
            path = self.__m_folder.m_path / self.GRU
            link = EvolutionRunFolder(path)
            state = link.m_read_status().get("state")
            if state == "finished":
                return True
            if (path / EvolutionRunStore.HISTORY_FILE).is_file():  # stopped: a new run of its best
                number = len(list(path.parent.glob(f"{self.GRU}*"))) + 1
                old = path.replace(path.with_name(f"{self.GRU}{number}"))
                best = old / MethodHandover.GRU_MODEL
                values = GruPlayer.s_Read(self.__m_torch, best) if best.is_file() else None
            else:
                values = None
            values = values or GruConverter.s_FromEvolved(self.__m_torch, joined)
            path.mkdir(parents=True, exist_ok=True)
            settings = StudioSettings(self.__m_folder.m_root)
            rule = TrainingRating()
            rule.m_from_dict({**self.__m_rule.m_to_dict(),
                              **settings.m_teacher()})
            rule.m_save(path)
            settings.m_mark(path)
            plan, minutes = TrainingSettings.s_Load(self.__m_folder.m_root, "gru"), (
                self.__m_step.m_minutes
            )
            plan.m_change({
                "minutes": minutes, "layers": self.GRU_LAYERS, "networks": 0, "units_2": 0,
                "units": max(plan.m_get("units"), *GruStack.s_Widths(values)),
            })
            plan.m_save(path)
            self.__m_torch.save(values, path / ChampionSeeder.GRU)
            done = GruGenerationTrainer(
                scenes, [path], 1, "", minutes, StepFolder.s_Seed(path)).m_train()
            state = link.m_read_status().get("state")
            if done.m_is_err() and state != "stopped":
                raise ValueError(done.m_get_message())
            print(done.m_get_message(), flush=True)
            return state == "finished"
        except Exception:
            raise
        finally:
            pass

    def m_teacher(self, joined: Path) -> GruPlayer | None:
        """Return the GRU of a joined step when it does better than the joined network."""
        try:
            stored = joined / self.GRU / MethodHandover.GRU_MODEL
            facts = [EvolutionRunFolder(path).m_read_status().get("facts") or {}
                     for path in (joined / self.GRU, joined)]
            if not stored.is_file() or not all(facts):
                return None
            gru, whole = (self.__m_rule.m_quality(known) for known in facts)
            print(f"the GRU has quality {gru:.3f}, the joined network {whole:.3f}: "
                  f"{'the GRU teaches' if gru > whole else 'the joined network teaches'}",
                  flush=True)
            if gru <= whole:
                return None
            device = "cuda" if self.__m_torch.cuda.is_available() else "cpu"
            return GruPlayer(self.__m_torch, GruPlayer.s_Read(self.__m_torch, stored), device)
        except Exception:
            raise
        finally:
            pass

    def __m_shrink(self) -> bool:
        """Evolve the newest joined network smaller; False after a stop."""
        try:
            folder, joined = self.__m_folder, None
            for home in reversed(StepFolder.s_All(folder.m_round, TrainingProgram.JOINED)):
                if home.m_done():
                    joined = home.m_path
                    break
            genome = None if joined is None else EvolutionRunFolder(joined).m_read_genome()
            if joined is None or genome is None:
                raise ValueError("there is no joined network yet")
            before = [home for home in StepFolder.s_All(folder.m_round, folder.m_column)
                      if (home.m_done() or {}).get("joined") == joined.name]
            if before:
                SpecialistSlimmer.s_GoOn(before[-1].m_path, folder.m_path)
            EvolutionRunFolder(folder.m_path).m_write_status(joined=joined.name)
            data = self.__m_load(MethodHandover.s_Times(joined))
            self.__m_rule.m_save(folder.m_path)
            StudioSettings(folder.m_root).m_mark(folder.m_path)
            plan = TrainingSettings.s_Load(folder.m_root, "hybrid")
            plan.m_change({"minutes": self.__m_step.m_minutes, "generations": 0})
            plan.m_save(folder.m_path)
            slimmer = SpecialistSlimmer(
                self.__m_torch, data, self.__m_rule, folder.m_path, self.m_teacher(joined)
            )
            return slimmer.m_slim(genome, self.__m_step.m_minutes) is not None
        except Exception:
            raise
        finally:
            pass
