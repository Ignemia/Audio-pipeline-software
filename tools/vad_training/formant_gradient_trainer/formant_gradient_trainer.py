"""Gradient training of a GRU, the raw material for HYBRID."""

import json
import math
import time
from pathlib import Path
from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from tools.app_log import AppLog
from tools.vad_training.answer_wiring import AnswerWiring
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.champion_seeder.utils import Champion_Grow_Gru, Champion_Vary_Gru
from tools.vad_training.enums import FormantModelKind
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_gradient_trainer.utils import Formant_Gru_View, Formant_Pace
from tools.vad_training.formant_neat_trainer.utils import Formant_Activation_Auc
from tools.vad_training.formant_tensor_data import FormantTensorData
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.generation_leader import GenerationLeader
from tools.vad_training.gru_child import GruChild
from tools.vad_training.gru_founder import GruFounder
from tools.vad_training.gru_player import GruPlayer
from tools.vad_training.gru_stack import GruStack
from tools.vad_training.gru_tailor import GruTailor
from tools.vad_training.regression_watch import RegressionWatch
from tools.vad_training.teacher_judge import TeacherJudge
from tools.vad_training.teacher_rating.utils import Teacher_Losses
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


class FormantGradientTrainer:
    """One GRU, on the same features and dev scenes as the NEAT runs.

    A GRU is the raw material for HYBRID, so it has a rule of its own (TeacherRating). It trains
    in generations: the learning rate falls within each one, and GruGenerationTrainer hands it a
    new network for the next. Setbacks are allowed. After a large one that lasts, or when it lets
    too much noise through, it goes back to one of its best versions and changes that at random.
    """

    HISTORY: str = "history.jsonl"
    BEST_CHECKPOINT: str = "best_model.pt"
    VIEW: str = "best_model_view.json"
    DECAY: float = 0.01
    WAIT_SECONDS: float = 5.0  # a GRU that waits for the others says so this often
    FIRST_SCENES: int = 512  # training scenes on which the start networks are compared

    def __init__(
        self,
        store: FormantFeatureStore,
        run_folder: Path,
        minutes: float = K.MINUTES_PER_SEED,
        steps: int = 0,
        batch_scenes: int = K.BATCH_SCENES,
    ) -> None:
        """Bind the data and the limits, which count only for a folder without settings."""
        try:
            self.__m_store: FormantFeatureStore = store
            self.__m_folder: Path = Path(run_folder)
            self.__m_limits: dict[str, float] = {"minutes": minutes, "scenes": batch_scenes}
            if steps:
                self.__m_limits["steps"] = steps
            self.__m_torch: Any = None
            self.__m_data: FormantTensorData | None = None
            self.__m_judge: TeacherJudge | None = None
            self.__m_stack: GruStack | None = None
            self.__m_optimiser: Any = None
            self.__m_scaler: Any = None
            self.__m_watch: RegressionWatch = RegressionWatch(1.0, 1, 0)
            self.__m_history: list[dict[str, Any]] = []
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(self.__m_folder)
            self.__m_settings: TrainingSettings = TrainingSettings("gru")
            self.__m_seed: int = 0
            self.__m_step: int = 0  # through all generations
            self.__m_generation: int = 1
            self.__m_origin: str = ""  # of this generation, until its first check has told it
            self.__m_began: int = 0  # steps before this generation
            self.__m_turned: int = 0  # the step at which it last went back
            self.__m_stale: int = 0
            self.__m_pressed: float = 0.0  # used part of this generation's time (m_press)
            self.__m_left: float | None = None
            self.__m_told: float = 0.0
            self.__m_best: float = float("inf")  # of the whole run
            self.__m_kept: tuple[float, Any] = (float("inf"), None)  # best of this generation
            self.__m_path: str = ""
            self.m_used: float = 0.0  # seconds of training
            self.m_is_open: bool = False  # False: stopped, out of time or finished
            self.m_name: str = f"GRU {self.s_Seed(self.__m_folder) + 1}"
        except Exception as exc:
            raise RuntimeError("Failed to initialize FormantGradientTrainer") from exc
        finally:
            pass

    @staticmethod
    def s_Seed(folder: Path) -> int:
        """Return the number at the end of a run's folder name."""
        try:
            return int("".join(filter(str.isdigit, Path(folder).name)) or 0)
        except ValueError as exc:
            return AppLog.s_Expected(exc, 0)
        finally:
            pass

    def m_get_history(self) -> list[dict[str, Any]]:
        """Return one record per dev check."""
        try:
            return list(self.__m_history)
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass

    def m_train(self, kind: FormantModelKind, seed: int) -> ServiceResult[str]:
        """Train alone, each generation from the best version so far; returns the model's path."""
        try:
            if kind != FormantModelKind.GRU:
                return ServiceResult.s_Err(
                    f"Gradient training is for GRU, not {kind.value}",
                    StatusCode.INVALID_PARAMETER,
                )
            if (self.__m_folder / self.HISTORY).is_file():
                return ServiceResult.s_Err(f"{self.__m_folder} already holds a run: choose "
                                           "another folder", StatusCode.INVALID_PARAMETER)
            torch = TorchModuleHost().m_require("torch")
            self.m_open(torch, FormantTensorData(self.__m_store, torch), seed)
            for number in range(1, self.m_generations() + 1):
                if number > 1 and self.m_is_open:
                    best = min(self.m_pool(), key=lambda child: child.m_error)
                    self.m_begin(number, best)
                while self.m_is_open and self.m_is_busy():
                    self.m_step()
            return self.m_close()
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.__m_link.m_write_status(state="failed")
            return ServiceResult.s_Err(f"Gradient training failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_open(self, torch: Any, data: FormantTensorData, seed: int) -> bool:
        """Read the settings and build the first network; the data may be shared."""
        try:
            if (self.__m_folder / self.HISTORY).is_file():
                raise ValueError(f"{self.__m_folder} already holds a run")
            self.__m_torch, self.__m_data, self.__m_seed = torch, data, seed
            if (self.__m_folder / TrainingSettings.FILE).is_file():
                self.__m_settings = TrainingSettings.s_Load(self.__m_folder, "gru")
            else:
                self.__m_settings.m_change(self.__m_limits)
            self.__m_judge = TeacherJudge(torch, data, TrainingRating.s_Load(self.__m_folder))
            torch.manual_seed(seed)
            plan = self.__m_settings
            self.__m_folder.mkdir(parents=True, exist_ok=True)
            self.__m_link.m_write_status(
                state="running", kind="gru", seed=seed, step=0, generation=1, waiting=True,
                generations=self.m_generations(), trained_seconds=0.0,
                budget_seconds=60.0 * plan.m_get("minutes"),
            )
            values = self.__m_first_values()
            self.__m_stack = self.__m_build(values or plan.m_widths(), values)
            self.m_is_open = True
            self.__m_renew()
            return True if values is None else self.__m_check(None)
        except Exception:
            self.__m_link.m_write_status(state="failed")
            raise
        finally:
            pass

    def m_generations(self) -> int:
        """Return how many generations are wanted."""
        try:
            return int(self.__m_settings.m_get("generations"))
        except Exception:
            raise
        finally:
            pass

    def m_begin(self, number: int, child: GruChild) -> bool:
        """Start a generation with a new network, which is judged first."""
        try:
            self.__m_generation, self.__m_began = number, self.__m_step
            self.__m_stack = self.__m_build(child.m_values, child.m_values)
            self.__m_origin = child.m_origin
            self.__m_kept = (float("inf"), None)
            self.__m_renew()
            return self.__m_check(None)
        except Exception as exc:
            raise ValueError(f"{self.m_name} cannot go on with {child.m_origin}: {exc}") from exc
        finally:
            pass

    def m_best_error(self) -> float:
        """Return the lowest error of the whole run."""
        try:
            return self.__m_best
        except Exception as exc:
            return AppLog.s_Handled(exc, float("inf"))
        finally:
            pass

    def m_press(self, used: float, left: float) -> bool:
        """Say what part of the generation's time is used, 0 to 1; it counts like its steps.

        left is the time in seconds that all generations still have, for the window.
        """
        try:
            self.__m_pressed = used
            self.__m_left = round(left, 1) if math.isfinite(left) else None
            return used < 1.0
        except Exception:
            raise
        finally:
            pass

    def m_is_busy(self) -> bool:
        """True while this generation has steps and time left."""
        try:
            plan = self.__m_settings
            patience = plan.m_get("patience")
            done = self.__m_step - self.__m_began >= plan.m_get("steps") or self.__m_pressed >= 1.0
            return self.m_is_open and not done and not 0 < patience <= self.__m_stale
        except Exception:
            raise
        finally:
            pass

    def m_pool(self) -> list[GruChild]:
        """Return this generation's best version and the last one, when that is another."""
        try:
            if self.__m_stack is None or self.__m_judge is None:
                return []
            error, values = self.__m_kept
            pool = [] if values is None else [GruChild(values, error, self.m_name)]
            last = self.__m_stack.m_values()
            return [*pool, GruChild(last, self.__m_judge.m_error(last), self.m_name)]
        except Exception:
            raise
        finally:
            pass

    def m_wait(self) -> bool:
        """Obey the window and say that it waits for the others."""
        try:
            if self.__m_link.m_obey() < 0.0:
                self.m_is_open = False
            elif time.time() - self.__m_told > self.WAIT_SECONDS:
                self.__m_told = time.time()
                self.__m_link.m_write_status(
                    state="running", waiting=True, left_seconds=self.__m_left
                )
            return self.m_is_open
        except Exception:
            raise
        finally:
            pass

    def m_close(self, final: GruChild | None = None) -> ServiceResult[str]:
        """Finish; final is a last combination, kept when it is better than all before."""
        try:
            if final is not None and final.m_error < self.__m_best:
                self.m_begin(self.__m_generation, final)
            state = self.__m_link.m_read_status().get("state")
            if state not in ("stopped", "again"):
                self.__m_link.m_write_status(
                    state="finished" if self.__m_path else "failed", step=self.__m_step,
                    waiting=False, trained_seconds=round(self.m_used, 1),
                )
            self.m_is_open = False
            if not self.__m_path:
                return ServiceResult.s_Err("No usable model was found", StatusCode.ERROR)
            text = (f"{self.m_name}: best dev loss {self.__m_best % TeacherJudge.LOUD:.3f} after "
                    f"{self.__m_step} steps")
            return ServiceResult.s_Ok(self.__m_path, text)
        except Exception as exc:
            AppLog.s_Failed(exc)
            return ServiceResult.s_Err(f"Training cannot be finished: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_take_later(self) -> list[tuple[str, Any]]:
        """Return commands for the whole family that arrived with this run."""
        try:
            return self.__m_link.m_take_later()
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass

    def __m_build(self, shape: Any, values: dict[str, Any] | None) -> GruStack:
        """Return a network with these values, or a random one; shape: widths or values."""
        try:
            if self.__m_data is None:
                raise ValueError("there is no data")
            drop, device = self.__m_settings.m_get("dropout") / 100.0, self.__m_data.m_device
            stack = (GruStack.s_Open(self.__m_torch, values, device, drop) if values is not None
                     else GruStack(self.__m_torch, tuple(shape), drop, device))
            return AnswerWiring.s_Gru(stack, self.__m_settings, self.__m_folder)
        except Exception:
            raise
        finally:
            pass

    def __m_renew(self) -> bool:
        """Start anew what belongs to one generation: optimiser and setbacks."""
        try:
            if self.__m_stack is None:
                raise ValueError("there is no network")
            torch, plan = self.__m_torch, self.__m_settings
            self.__m_optimiser = torch.optim.AdamW(
                self.__m_stack.m_parameters(), weight_decay=self.DECAY
            )
            self.__m_scaler = torch.amp.GradScaler("cuda", enabled=self.__m_stack.m_is_fast)
            self.__m_watch = RegressionWatch(
                plan.m_get("setback") / 100.0, int(plan.m_get("setback_checks")),
                self.__m_seed + self.__m_generation,
            )
            self.__m_turned, self.__m_stale = self.__m_step, 0
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_first_values(self) -> dict[str, Any] | None:
        """Return the best start network made from the best GRU so far; None: start at random.

        A run set to do so adds the best evolved networks first (GruFounder). The best GRU gets
        more layers when the settings want them, but it cannot lose any.
        """
        try:
            torch, path = self.__m_torch, self.__m_folder / ChampionSeeder.GRU
            if not path.is_file() or self.__m_data is None or self.__m_judge is None:
                return None
            stored, plan = GruPlayer.s_Read(torch, path), self.__m_settings
            widths, old = plan.m_widths(), GruStack.s_Widths(stored)
            narrow = max(widths) < max(old) and not plan.s_IsControl(self.m_name)
            if len(widths) < len(old) or narrow:
                print(f"{self.m_name} is built differently from the best GRU: it starts at "
                      "random", flush=True)
                return None
            values = None
            if plan.m_get("networks"):
                founder = GruFounder(torch, self.__m_judge)
                values = founder.m_build(stored, self.__m_folder, max(widths))
            if values is None:
                values = Champion_Grow_Gru(torch, stored, max(*widths, *old), len(old))
            if values is None:
                return None
            values = GruTailor.s_Deepen(torch, values, len(widths))
            step, best, chosen = plan.m_get("seed_step") / 100.0, float("inf"), values
            scenes = self.__m_data.m_take("train", slice(self.FIRST_SCENES))
            for number in range(int(plan.m_get("seeds"))):
                family = Champion_Vary_Gru(torch, values, step) if number else values
                answers = GruPlayer(torch, family, scenes[0].device).m_answers(scenes[0])
                error = self.__m_judge.m_judge_error(answers, (scenes[0], scenes[1], scenes[2]))
                if error < best:
                    best, chosen = error, family
            return chosen
        except Exception:
            raise
        finally:
            pass

    def m_step(self) -> float:
        """Train one step, with a check when it is due; returns the seconds it took."""
        try:
            began, torch, plan = time.time(), self.__m_torch, self.__m_settings
            if self.__m_stack is None or self.__m_data is None or self.__m_judge is None:
                raise ValueError("m_open comes first")
            features = self.__m_data.m_get("train")[0]
            count = min(int(plan.m_get("scenes")), features.shape[0])
            pick = torch.randperm(features.shape[0])[:count].to(features.device)
            done, wanted = self.__m_step - self.__m_began, plan.m_get("steps")
            for group in self.__m_optimiser.param_groups:
                group["lr"] = Formant_Pace(
                    plan.m_get("learning_rate"), self.__m_step - self.__m_turned,
                    max(done / wanted, self.__m_pressed),
                )
            heard, known, _ = self.__m_data.m_take("train", pick)
            heard = heard + plan.m_get("variation") * torch.randn_like(heard[:, :1])
            self.__m_stack.m_practise(True)
            losses = Teacher_Losses(torch, self.__m_judge.m_rule,
                                    self.__m_stack.m_forward(heard)[None], known, False)
            losses += self.__m_stack.m_job_loss(known, plan.m_get("trait_jobs") / 100)
            self.__m_optimiser.zero_grad()
            self.__m_scaler.scale(losses.sum()).backward()
            self.__m_scaler.unscale_(self.__m_optimiser)
            torch.nn.utils.clip_grad_norm_(self.__m_stack.m_parameters(), 1.0)
            self.__m_scaler.step(self.__m_optimiser)
            self.__m_scaler.update()
            loss = float(losses[0].detach())  # waits until the card is done
            self.__m_step += 1
            waited = self.__m_link.m_obey()
            if waited < 0.0:
                self.m_is_open = False
                return time.time() - began
            self.m_used += time.time() - began - waited
            if self.m_used > plan.m_seconds():
                self.m_is_open = False
            last = not self.m_is_busy()
            if self.__m_step % int(plan.m_get("check_every")) == 0 or self.__m_step == 1 or last:
                self.__m_check(loss)
            return time.time() - began - waited
        except Exception:
            raise
        finally:
            pass

    def __m_check(self, loss: float | None) -> bool:
        """Judge the network, keep it when it is better, and go back after a setback."""
        try:
            if self.__m_stack is None or self.__m_data is None or self.__m_judge is None:
                raise ValueError("m_open comes first")
            stack, scenes = self.__m_stack, self.__m_data.m_get("dev")
            stack.m_practise(False)
            with self.__m_torch.no_grad():
                answers = stack.m_forward(scenes[0].float())
            error = self.__m_judge.m_judge_error(answers, scenes)
            shown = error % TeacherJudge.LOUD
            self.__m_stale = 0 if error < self.__m_kept[0] else self.__m_stale + 1
            if error < self.__m_kept[0]:
                self.__m_kept = error, (now := stack.m_values())
                view = Formant_Gru_View(now["gru"], now["head"], {"kind": "gru"}, now.get("traits"))
                GenerationLeader(self.__m_link, self.__m_generation, 1).m_add([view], [shown])
            if error < self.__m_best:
                self.__m_best = error
                facts = self.__m_judge.m_measure(answers, scenes) | {"neurons": None, "links": None}
                self.__m_link.m_write_status(facts=facts)
                self.__m_path = self.__m_save(error % TeacherJudge.LOUD, facts)
            auc = Formant_Activation_Auc(answers.cpu().numpy(), scenes[1].cpu().numpy())
            self.__m_record(shown if loss is None else loss, shown, auc)
            self.__m_told = time.time()
            self.__m_link.m_write_status(
                state="running", step=self.__m_step, generation=self.__m_generation,
                waiting=False, trained_seconds=round(self.m_used, 1), left_seconds=self.__m_left,
            )
            if self.__m_watch.m_is_new(error):
                self.__m_watch.m_keep(error, stack.m_values())
            if self.__m_watch.m_see(error, error >= TeacherJudge.LOUD):
                version, strength = self.__m_watch.m_back()
                stack.m_load(Champion_Vary_Gru(self.__m_torch, version, strength))
                self.__m_optimiser = self.__m_torch.optim.AdamW(
                    stack.m_parameters(), weight_decay=self.DECAY)
                self.__m_turned = self.__m_step
                print(f"{self.m_name}, setback {self.__m_watch.m_get_count()}: back to an earlier "
                      f"version, changed by {100.0 * strength:.0f} %", flush=True)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_record(self, loss: float, score: float, auc: float) -> bool:
        """Append and print one dev check."""
        try:
            best = self.__m_best % TeacherJudge.LOUD
            record: dict[str, Any] = {
                "step": float(self.__m_step), "generation": self.__m_generation,
                "batch_loss": loss, "dev_loss": score, "best_dev_loss": best, "dev_auc": auc,
            }
            record["facts"] = self.__m_link.m_read_status().get("facts")  # of the best one
            if self.__m_origin:
                record["origin"], self.__m_origin = self.__m_origin, ""
            self.__m_history.append(record)
            with open(self.__m_folder / self.HISTORY, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")
            print(f"{self.m_name} step {self.__m_step:6d}  dev loss {score:.3f}  best {best:.3f}  "
                  f"auc {auc:.3f}  {record.get('origin', '')}", flush=True)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_save(self, score: float, facts: dict[str, Any]) -> str:
        """Write the best model so far, replacing the file whole."""
        try:
            if self.__m_stack is None or self.__m_data is None:
                raise ValueError("there is no network")
            note = {
                "seed": self.__m_seed, "steps": self.__m_step, "dev_loss": round(score, 4),
                "dev_auc": TrainingRating.s_Opening(facts), "facts": facts,
                "kind": FormantModelKind.GRU.value,
            }
            (mean, std), values = self.__m_data.m_scale, self.__m_stack.m_values()
            path = self.__m_folder / self.BEST_CHECKPOINT
            partial = path.with_suffix(".tmp")
            self.__m_torch.save({**values, "mean": mean, "std": std, "note": note}, partial)
            self.__m_link.s_Swap(partial, path)
            view = Formant_Gru_View(values["gru"], values["head"], note, values.get("traits", 0))
            self.__m_link.s_Write(self.__m_folder / self.VIEW, json.dumps(view).encode("utf-8"))
            return str(path)
        except Exception:
            raise
        finally:
            pass
