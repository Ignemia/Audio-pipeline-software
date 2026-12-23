"""Gradient training of a GRU, the raw material for HYBRID."""

import json
import time
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.champion_seeder.utils import (
    Champion_Grow_Gru,
    Champion_Vary_Gru,
)
from tools.vad_training.enums import FormantModelKind
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_gradient_trainer.utils import (
    Formant_Gru_View,
    Formant_Pace,
)
from tools.vad_training.formant_neat_trainer.utils import (
    Formant_Activation_Auc,
)
from tools.vad_training.formant_tensor_data import FormantTensorData
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gru_founder import GruFounder
from tools.vad_training.gru_player import GruPlayer
from tools.vad_training.regression_watch import RegressionWatch
from tools.vad_training.teacher_judge import TeacherJudge
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.teacher_rating.utils import Teacher_Losses, Teacher_Open_Noise
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Average_Voice, Rating_Measure
from tools.vad_training.training_settings import TrainingSettings


class FormantGradientTrainer:
    """One seed, on the same features and dev scenes as the NEAT runs.

    A GRU is the raw material for HYBRID, so it has a rule of its own (TeacherRating) and searches
    boldly: the learning rate stays high and setbacks are allowed. After a large one that lasts,
    or when it lets too much noise through, it goes back to one of its best versions, changes that
    at random and rushes on.
    """

    HISTORY: str = "history.jsonl"
    BEST_CHECKPOINT: str = "best_model.pt"
    VIEW: str = "best_model_view.json"
    DECAY: float = 0.01
    LOUD: float = 1000.0  # added to the error of a version that is too loud: it loses to any other

    def __init__(
        self,
        store: FormantFeatureStore,
        run_folder: Path,
        minutes: float = K.MINUTES_PER_SEED,
        steps: int = 0,
        batch_scenes: int = K.BATCH_SCENES,
    ) -> None:
        """Bind the data and the limits; steps 0 means until the time cap or no more progress."""
        try:
            self.__m_store: FormantFeatureStore = store
            self.__m_folder: Path = Path(run_folder)
            self.__m_minutes: float = minutes
            self.__m_steps: int = steps
            self.__m_batch_scenes: int = batch_scenes
            self.__m_torch: Any = None
            self.__m_data: dict[str, tuple[Any, Any, Any]] = {}
            self.__m_scale: tuple[np.ndarray, np.ndarray] = (np.zeros(0), np.ones(0))
            self.__m_parameters: list[Any] = []
            self.__m_modules: list[Any] = []
            self.__m_tensors: FormantTensorData | None = None
            self.__m_history: list[dict[str, float]] = []
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(self.__m_folder)
            self.__m_rating: TeacherRating = TeacherRating()
            self.__m_floor: dict[str, Any] = {}
            self.__m_settings: TrainingSettings = TrainingSettings("gru")
        except Exception as exc:
            raise RuntimeError("Failed to initialize FormantGradientTrainer") from exc
        finally:
            pass

    def m_get_history(self) -> list[dict[str, float]]:
        """Return one record per dev check."""
        try:
            return list(self.__m_history)
        except Exception:
            return []
        finally:
            pass

    def m_train(self, kind: FormantModelKind, seed: int) -> ServiceResult[str]:
        """Train and save the GRU with the lowest dev loss; returns its path."""
        try:
            if kind != FormantModelKind.GRU:
                return ServiceResult.s_Err(
                    f"Gradient training is for GRU, not {kind.value}",
                    StatusCode.INVALID_PARAMETER,
                )
            if (self.__m_folder / self.HISTORY).is_file():
                return ServiceResult.s_Err(
                    f"{self.__m_folder} already holds a run: choose another folder",
                    StatusCode.INVALID_PARAMETER,
                )
            self.__m_torch = TorchModuleHost().m_require("torch")
            name = kind.value
            self.__m_rating.m_from_dict(TrainingRating.s_Load(self.__m_folder).m_to_dict())
            if (self.__m_folder / TrainingSettings.FILE).is_file():
                self.__m_settings = TrainingSettings.s_Load(self.__m_folder, name)
            else:
                self.__m_settings = TrainingSettings(name)
                self.__m_settings.m_change(
                    {"steps": self.__m_steps, "minutes": self.__m_minutes,
                     "scenes": self.__m_batch_scenes}
                )
            self.__m_torch.manual_seed(seed)
            data = self.__m_tensors = FormantTensorData(self.__m_store, self.__m_torch)
            self.__m_scale = data.m_scale
            self.__m_data = {split: data.m_get(split) for split in ("train", "dev")}
            self.__m_build_gru(int(self.__m_settings.m_get("units")))
            self.__m_seed_gru()
            self.__m_folder.mkdir(parents=True, exist_ok=True)
            self.__m_link.m_write_status(
                state="running", kind=kind.value, seed=seed, step=0,
                budget_seconds=self.__m_settings.m_get("minutes") * 60.0, trained_seconds=0.0,
            )
            result = self.__m_fit(seed)
            stopped = self.__m_link.m_read_status().get("state") in ("stopped", "again")
            if result.m_is_err() and not stopped:
                self.__m_link.m_write_status(state="failed")
            return result
        except Exception as exc:
            self.__m_link.m_write_status(state="failed")
            return ServiceResult.s_Err(f"Gradient training failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_build_gru(self, units: int) -> bool:
        """A small gated network: the yardstick NEAT is compared with."""
        try:
            torch = self.__m_torch
            device = self.__m_data["train"][0].device
            layers = int(self.__m_settings.m_get("layers"))
            drop = self.__m_settings.m_get("dropout") / 100.0
            gru = torch.nn.GRU(
                K.BAND_COUNT, units, layers, batch_first=True, dropout=drop if layers > 1 else 0.0
            ).to(device)
            head = torch.nn.Linear(units, N.OUTPUT_COUNT).to(device)
            self.__m_modules = [gru, head]
            self.__m_parameters = [*gru.parameters(), *head.parameters()]
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_seed_gru(self) -> bool:
        """Start from the best GRU so far, or the best of its slightly changed variants.

        A run set to do so adds the best evolved networks first (GruFounder). A best GRU larger
        than the settings say keeps its size.
        """
        try:
            torch, path = self.__m_torch, self.__m_folder / ChampionSeeder.GRU
            if not path.is_file():
                return False
            stored, plan = GruPlayer.s_Read(torch, path), self.__m_settings
            units, layers = int(plan.m_get("units")), int(plan.m_get("layers"))
            values = None
            if plan.m_get("networks") and self.__m_tensors is not None:
                judge = TeacherJudge(torch, self.__m_tensors, self.__m_rating)
                values = GruFounder(torch, judge).m_build(stored, self.__m_folder, units)
            if values is None:
                size = max(units, stored["head"]["weight"].shape[1])
                values = Champion_Grow_Gru(torch, stored, size, layers)
            if values is None:
                print("the best GRU is built differently: starting fresh", flush=True)
                return False
            self.__m_build_gru(values["head"]["weight"].shape[1])
            gru, head = self.__m_modules
            self.__m_practise(False)
            step = self.__m_settings.m_get("seed_step") / 100.0
            best, chosen = float("inf"), values
            for number in range(int(self.__m_settings.m_get("seeds"))):
                family = Champion_Vary_Gru(torch, values, step) if number else values
                gru.load_state_dict(family["gru"])
                head.load_state_dict(family["head"])
                loss = self.__m_first_loss()
                if loss < best:
                    best, chosen = loss, family
            gru.load_state_dict(chosen["gru"])
            head.load_state_dict(chosen["head"])
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_first_loss(self) -> float:
        """Return the loss of the current values on a fixed part of the training scenes."""
        try:
            torch = self.__m_torch
            count = 4 * int(self.__m_settings.m_get("scenes"))
            features, labels, targets = (part[:count] for part in self.__m_data["train"])
            with torch.no_grad():
                answers = self.__m_forward(features.float())
                loss = Teacher_Losses(torch, self.__m_rating, answers, labels, targets, True)
                return float(loss[0]) + self.__m_loud(answers, labels)
        except Exception:
            raise
        finally:
            pass

    def __m_loud(self, answers: Any, labels: Any) -> float:
        """Return LOUD when a GRU lets through too much noise to go on, else 0."""
        try:
            share = float(Teacher_Open_Noise(answers, labels)[0])
            return self.LOUD if share >= TeacherRating.LOUDEST else 0.0
        except Exception:
            raise
        finally:
            pass

    def __m_forward(self, features: Any) -> Any:
        """Return (1, scenes, hops, 11) values in (-1, 1)."""
        try:
            torch = self.__m_torch
            gru, head = self.__m_modules
            memory = gru(features)[0]
            if gru.training:
                drop = self.__m_settings.m_get("dropout") / 100.0
                memory = torch.nn.functional.dropout(memory, drop)
            return torch.tanh(head(memory))[None]
        except Exception:
            raise
        finally:
            pass

    def __m_fit(self, seed: int) -> ServiceResult[str]:
        """Adam until the time cap, the step limit or no more dev progress."""
        try:
            torch = self.__m_torch
            features, labels, targets = self.__m_data["train"]
            dev_features, dev_labels, dev_targets = self.__m_data["dev"]
            plan = self.__m_settings
            optimiser = torch.optim.AdamW(self.__m_parameters, weight_decay=self.DECAY)
            turned = 0
            watch = RegressionWatch(
                plan.m_get("setback") / 100.0, int(plan.m_get("setback_checks")), seed
            )
            best, stale, step, path = float("inf"), 0, 0, ""
            variation = plan.m_get("variation")
            known = dev_targets.cpu().numpy()
            wanted, every = int(plan.m_get("steps")), int(plan.m_get("check_every"))
            self.__m_floor = Rating_Average_Voice(
                targets.cpu().numpy(), dev_labels.cpu().numpy(), known
            )
            self.__m_rating.m_floor = self.__m_floor
            began = time.time()
            while True:
                count = min(int(plan.m_get("scenes")), features.shape[0])
                pick = torch.randperm(features.shape[0])[:count].to(features.device)
                for group in optimiser.param_groups:
                    group["lr"] = Formant_Pace(plan.m_get("learning_rate"), step - turned, 0.0)
                heard = features[pick].float()
                heard = heard + variation * torch.randn_like(heard[:, :1])
                self.__m_practise(True)
                answers = self.__m_forward(heard)
                losses = Teacher_Losses(
                    torch, self.__m_rating, answers, labels[pick], targets[pick], False
                )
                optimiser.zero_grad()
                losses.sum().backward()
                torch.nn.utils.clip_grad_norm_(self.__m_parameters, 1.0)
                optimiser.step()
                step += 1
                waited = self.__m_link.m_obey()
                if waited < 0.0:
                    break
                began += waited
                last = bool(wanted and step >= wanted)
                last = last or time.time() - began > plan.m_seconds()
                if step % every and step > 1 and not last:
                    continue
                self.__m_practise(False)
                with torch.no_grad():
                    answers = self.__m_forward(dev_features)
                    judged = Teacher_Losses(
                        torch, self.__m_rating, answers, dev_labels, dev_targets, True
                    )
                    loud = self.__m_loud(answers, dev_labels)
                score, outputs = float(judged[0]), answers[0].cpu().numpy()
                stale = 0 if score + loud < best else stale + 1
                auc = Formant_Activation_Auc(outputs, dev_labels.cpu().numpy())
                if score + loud < best:
                    best = score + loud
                    facts = Rating_Measure(outputs, dev_labels.cpu().numpy(), known)
                    facts.update(neurons=None, links=None, floor=self.__m_floor)
                    self.__m_link.m_write_status(facts=facts)
                    path = self.__m_save(seed, step, score, facts)
                self.__m_record(step, float(losses[0].detach()), score, best % self.LOUD, auc)
                over = last or 0 < plan.m_get("patience") <= stale
                self.__m_link.m_write_status(
                    state="finished" if over else "running", step=step,
                    trained_seconds=round(time.time() - began, 1),
                )
                if over:
                    break
                if self.__m_is_time_to_go_back(watch, score + loud):
                    optimiser = torch.optim.AdamW(self.__m_parameters, weight_decay=self.DECAY)
                    turned = step
            if not path:
                return ServiceResult.s_Err("No usable model was found", StatusCode.ERROR)
            text = f"best dev loss {best % self.LOUD:.3f} after {step} steps"
            return ServiceResult.s_Ok(path, text)
        except Exception as exc:
            return ServiceResult.s_Err(f"Fitting failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_is_time_to_go_back(self, watch: RegressionWatch, score: float) -> bool:
        """Keep good versions; after a lasting setback load a changed one. True: it went back."""
        try:
            modules = dict(zip(("gru", "head"), self.__m_modules, strict=True))
            if watch.m_is_new(score):
                watch.m_keep(score, {
                    part: {name: value.detach().clone() for name, value in
                           module.state_dict().items()} for part, module in modules.items()
                })
            if not watch.m_see(score, score >= self.LOUD):
                return False
            version, strength = watch.m_back()
            changed = Champion_Vary_Gru(self.__m_torch, version, strength)
            for part, module in modules.items():
                module.load_state_dict(changed[part])
            print(f"setback {watch.m_get_count()}: back to an earlier version, changed by "
                  f"{100.0 * strength:.0f} %", flush=True)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_practise(self, on: bool) -> bool:
        """Switch the random gaps of a GRU on for training and off for judging."""
        try:
            for module in self.__m_modules:
                module.train(on)
            return on
        except Exception:
            raise
        finally:
            pass

    def __m_record(self, step: int, loss: float, score: float, best: float, auc: float) -> bool:
        """Append and print one dev check."""
        try:
            record = {
                "step": float(step),
                "batch_loss": loss,
                "dev_loss": score,
                "best_dev_loss": best,
                "dev_auc": auc,
            }
            self.__m_history.append(record)
            with open(self.__m_folder / self.HISTORY, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")
            print(
                f"step {step:6d}  dev loss {score:.3f}  best {best:.3f}  auc {auc:.3f}",
                flush=True,
            )
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_save(self, seed: int, step: int, score: float, facts: dict[str, Any]) -> str:
        """Write the best model so far, replacing the file whole."""
        try:
            note = {
                "seed": seed,
                "steps": step,
                "dev_loss": round(score, 4),
                "dev_auc": round(facts["speech"], 4),
                "facts": facts,
                "kind": FormantModelKind.GRU.value,
            }
            mean, std = self.__m_scale
            gru, head = self.__m_modules
            path = self.__m_folder / self.BEST_CHECKPOINT
            partial = path.with_suffix(".tmp")
            self.__m_torch.save(
                {"gru": gru.state_dict(), "head": head.state_dict(), "mean": mean, "std": std,
                 "note": note},
                partial,
            )
            self.__m_link.s_Swap(partial, path)
            view = Formant_Gru_View(gru.state_dict(), head.state_dict(), note)
            self.__m_link.s_Write(self.__m_folder / self.VIEW, json.dumps(view).encode("utf-8"))
            return str(path)
        except Exception:
            raise
        finally:
            pass
