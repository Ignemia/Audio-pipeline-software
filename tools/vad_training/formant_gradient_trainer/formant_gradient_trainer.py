"""Gradient training: the GRU reference, or an evolved network's weights (HYBRID)."""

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
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_gradient_trainer.utils import (
    Formant_First_Genome,
    Formant_Gru_View,
    Formant_Losses,
    Formant_Pace,
    Formant_Side_By_Side,
    Formant_Store_Evolved,
    Formant_Teacher_Answers,
)
from tools.vad_training.formant_neat_trainer.utils import (
    Formant_Activation_Auc,
    Formant_Band_Targets,
)
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.layer_search import LayerSearch
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Average_Voice, Rating_Measure
from tools.vad_training.training_settings import TrainingSettings


class FormantGradientTrainer:
    """One seed, on the same features, loss and dev scenes as the NEAT runs."""

    HISTORY: str = "history.jsonl"
    BEST_CHECKPOINT: str = "best_model.pt"
    VIEW: str = "best_model_view.json"
    IMITATION: float = 4.0
    DECAY: float = 0.01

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
            self.__m_kind: FormantModelKind = FormantModelKind.GRU
            self.__m_torch: Any = None
            self.__m_data: dict[str, tuple[Any, Any, Any]] = {}
            self.__m_scale: tuple[np.ndarray, np.ndarray] = (np.zeros(0), np.ones(0))
            self.__m_parameters: list[Any] = []
            self.__m_modules: list[Any] = []
            self.__m_teacher: Any = None
            self.__m_network: EvolvedTorchNetwork | None = None
            self.__m_search: LayerSearch = LayerSearch([], 0.0)
            self.__m_history: list[dict[str, float]] = []
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(self.__m_folder)
            self.__m_asked: float = 0.0
            self.__m_rating: TrainingRating = TrainingRating.s_Load(self.__m_folder)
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

    def m_train(
        self, kind: FormantModelKind, seed: int, genome_path: str = "", teacher_path: str = ""
    ) -> ServiceResult[str]:
        """Train and save the model with the lowest dev loss; returns its path.

        A HYBRID with a teacher also learns to imitate that GRU (its translation).
        """
        try:
            if kind not in (FormantModelKind.GRU, FormantModelKind.HYBRID):
                return ServiceResult.s_Err(
                    f"Gradient training is for GRU and HYBRID, not {kind.value}",
                    StatusCode.INVALID_PARAMETER,
                )
            if (self.__m_folder / self.HISTORY).is_file():
                return ServiceResult.s_Err(
                    f"{self.__m_folder} already holds a run: choose another folder",
                    StatusCode.INVALID_PARAMETER,
                )
            self.__m_torch = TorchModuleHost().m_require("torch")
            self.__m_kind = kind
            if (self.__m_folder / TrainingSettings.FILE).is_file():
                self.__m_settings = TrainingSettings.s_Load(self.__m_folder, kind.value)
            else:
                self.__m_settings = TrainingSettings(kind.value)
                self.__m_settings.m_change(
                    {"steps": self.__m_steps, "minutes": self.__m_minutes,
                     "scenes": self.__m_batch_scenes}
                )
            self.__m_torch.manual_seed(seed)
            self.__m_load_data()
            if kind == FormantModelKind.GRU:
                self.__m_build_gru()
                self.__m_seed_gru()
            else:
                first = Formant_First_Genome(
                    self.__m_link, self.__m_settings, self.__m_rating,
                    self.__m_data["train"], genome_path, seed,
                )
                self.__m_network, self.__m_search = Formant_Side_By_Side(
                    self.__m_torch, self.__m_settings, first, self.__m_data["train"][0].device
                )
                self.__m_parameters = self.__m_network.m_get_parameters()
            if teacher_path:
                features = self.__m_data["train"][0]
                self.__m_teacher = Formant_Teacher_Answers(self.__m_torch, teacher_path, features)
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
            return ServiceResult.s_Err(f"Gradient training failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_load_data(self) -> bool:
        """Read, standardise and move both splits to the training device."""
        try:
            torch = self.__m_torch
            device = "cuda" if torch.cuda.is_available() else "cpu"
            for split in ("train", "dev"):
                loaded = self.__m_store.m_get(split)
                data = loaded.m_get_data()
                if loaded.m_is_err() or data is None:
                    raise RuntimeError(loaded.m_get_message())
                features, labels, bands = data
                if split == "train":
                    flat = features.reshape(-1, K.BAND_COUNT)
                    self.__m_scale = (flat.mean(axis=0), flat.std(axis=0) + 1e-3)
                mean, std = self.__m_scale
                # half precision for the many training scenes: several runs share one card
                exact = np.float16 if split == "train" and device == "cuda" else np.float32
                standard = ((features - mean) / std).astype(exact)
                targets = Formant_Band_Targets(bands).astype(np.float32)
                self.__m_data[split] = tuple(
                    torch.from_numpy(array).to(device) for array in (standard, labels, targets)
                )
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build_gru(self) -> bool:
        """A small gated network: the yardstick NEAT is compared with."""
        try:
            torch = self.__m_torch
            device = self.__m_data["train"][0].device
            units = int(self.__m_settings.m_get("units"))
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
        """Start from the best GRU so far, or the best of its slightly changed variants."""
        try:
            torch, path = self.__m_torch, self.__m_folder / ChampionSeeder.GRU
            if not path.is_file():
                return False
            gru, head = self.__m_modules
            stored = torch.load(path, weights_only=False, map_location="cpu")  # our own file
            plan = self.__m_settings
            self.__m_practise(False)
            values = Champion_Grow_Gru(
                torch, stored, int(plan.m_get("units")), int(plan.m_get("layers"))
            )
            if values is None:
                print("the best GRU is built differently: starting fresh", flush=True)
                return False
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
                return float(
                    Formant_Losses(
                        torch, self.__m_rating, self.__m_forward(features.float()), labels,
                        targets, True,
                    )[0]
                )
        except Exception:
            raise
        finally:
            pass

    def __m_forward(self, features: Any) -> Any:
        """Return (networks, scenes, hops, 11) values in (-1, 1), computed as the app would."""
        try:
            torch = self.__m_torch
            if self.__m_network is not None:
                return self.__m_network.m_forward(features)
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

    def __m_step(self, optimiser: Any, losses: list[Any]) -> bool:
        """Change the values once; networks trained side by side do not affect each other."""
        try:
            optimiser.zero_grad()
            self.__m_torch.stack(losses).sum().backward()
            if self.__m_network is None:
                self.__m_torch.nn.utils.clip_grad_norm_(self.__m_parameters, 1.0)
                optimiser.step()
                return True
            self.__m_network.m_clip_gradients()
            optimiser.step()
            return self.__m_network.m_keep_limits()
        except Exception:
            raise
        finally:
            pass

    def __m_narrow(self, optimiser: Any, scores: list[float], used: float) -> bool:
        """Drop the weaker numbers of layers when a stage of the search is over."""
        try:
            if self.__m_network is None:
                return False
            self.__m_search.m_note(scores)
            staying = self.__m_search.m_drop(used)
            if staying:
                self.__m_network.m_keep(staying, optimiser)
                self.__m_parameters = self.__m_network.m_get_parameters()
            return self.__m_link.m_write_status(layer_search=self.__m_search.m_table())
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
            best, stale, step, path = float("inf"), 0, 0, ""
            excerpt, variation = features.shape[1], plan.m_get("variation")
            if self.__m_kind == FormantModelKind.HYBRID:
                excerpt = min(excerpt, round(plan.m_get("excerpt") * K.SAMPLE_RATE / K.HOP_SAMPLES))
            known = dev_targets.cpu().numpy()
            wanted, every = int(plan.m_get("steps")), int(plan.m_get("check_every"))
            self.__m_floor = Rating_Average_Voice(
                targets.cpu().numpy(), dev_labels.cpu().numpy(), known
            )
            self.__m_rating.m_floor = self.__m_floor
            began = time.time()
            while True:
                count = min(int(plan.m_get("scenes")), features.shape[0])
                if self.__m_search.m_is_open():
                    count = max(1, count // 2)  # memory: many networks at once
                pick = torch.randperm(features.shape[0])[:count].to(features.device)
                part = slice(None)
                if excerpt < features.shape[1]:
                    begin = int(torch.randint(0, features.shape[1] - excerpt + 1, (1,)))
                    part = slice(begin, begin + excerpt)
                used = (time.time() - began) / (60.0 * plan.m_get("minutes"))
                used = max(used, step / wanted if wanted else 0.0)
                for group in optimiser.param_groups:
                    group["lr"] = Formant_Pace(plan.m_get("learning_rate"), step, used)
                heard = features[pick, part].float()
                heard = heard + variation * torch.randn_like(heard[:, :1])
                self.__m_practise(True)
                answers = self.__m_forward(heard)
                losses = Formant_Losses(
                    torch, self.__m_rating, answers, labels[pick, part], targets[pick], False
                )
                if self.__m_teacher is not None:
                    away = answers - self.__m_teacher[pick, part]
                    away = (away[:, :, K.BURN_IN_HOPS :] ** 2).mean(dim=(1, 2, 3))
                    losses = [loss + self.IMITATION * gap for loss, gap in
                              zip(losses, away, strict=True)]
                self.__m_step(optimiser, losses)
                step += 1
                waited = self.__m_obey()
                if waited < 0.0:
                    break
                began += waited
                last = bool(wanted and step >= wanted)
                last = last or time.time() - began > 60.0 * plan.m_get("minutes")
                if step % every and step > 1 and not last:
                    continue
                self.__m_practise(False)
                with torch.no_grad():
                    answers = self.__m_forward(dev_features)
                    judged = Formant_Losses(
                        torch, self.__m_rating, answers, dev_labels, dev_targets, True
                    )
                scores = [float(loss) for loss in judged]
                leader = int(np.argmin(scores))
                score, outputs = scores[leader], answers[leader].cpu().numpy()
                stale = 0 if score < best else stale + 1
                auc = Formant_Activation_Auc(outputs, dev_labels.cpu().numpy())
                if score < best:
                    best = score
                    facts = Rating_Measure(outputs, dev_labels.cpu().numpy(), known)
                    facts["floor"] = self.__m_floor
                    self.__m_link.m_write_status(facts=facts)
                    path = self.__m_save(seed, step, score, facts, leader)
                self.__m_narrow(optimiser, scores, used)
                self.__m_record(step, float(losses[leader].detach()), score, best, auc)
                over = last or 0 < plan.m_get("patience") <= stale
                self.__m_link.m_write_status(
                    state="finished" if over else "running", step=step,
                    trained_seconds=round(time.time() - began, 1),
                )
                if over:
                    break
            if not path:
                return ServiceResult.s_Err("No usable model was found", StatusCode.ERROR)
            return ServiceResult.s_Ok(path, f"best dev loss {best:.3f} after {step} steps")
        except Exception as exc:
            return ServiceResult.s_Err(f"Fitting failed: {exc}", StatusCode.ERROR)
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

    def __m_obey(self) -> float:
        """Carry out pause and stop; returns the seconds spent paused, -1 for stop."""
        try:
            link, paused, since = self.__m_link, False, time.time()
            if since - self.__m_asked < 0.5:
                return 0.0
            self.__m_asked = since
            while True:
                for command, _ in link.m_take_commands():
                    if command in (link.STOP, link.AGAIN):
                        link.m_write_status(
                            state="stopped" if command == link.STOP else "again"
                        )
                        return -1.0
                    paused = command == link.PAUSE
                if not paused:
                    return time.time() - since
                link.m_write_status(state="paused")
                time.sleep(0.5)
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

    def __m_save(
        self, seed: int, step: int, score: float, facts: dict[str, Any], leader: int
    ) -> str:
        """Write the best model so far, replacing the file whole."""
        try:
            note = {
                "seed": seed,
                "steps": step,
                "dev_loss": round(score, 4),
                "dev_auc": round(facts["speech"], 4),
                "facts": facts,
                "kind": self.__m_kind.value,
            }
            mean, std = self.__m_scale
            if self.__m_kind == FormantModelKind.GRU:
                gru, head = self.__m_modules
                path = self.__m_folder / self.BEST_CHECKPOINT
                partial = path.with_suffix(".tmp")
                self.__m_torch.save(
                    {"gru": gru.state_dict(), "head": head.state_dict(), "mean": mean,
                     "std": std, "note": note},
                    partial,
                )
                partial.replace(path)
                view = Formant_Gru_View(gru.state_dict(), head.state_dict(), note)
                (self.__m_folder / self.VIEW).write_text(json.dumps(view), encoding="utf-8")
                return str(path)
            if self.__m_network is None:
                raise RuntimeError("no network was built")
            tuned = self.__m_network.m_genome(leader)
            note["hidden_layers"] = LayerDepthBuilder.s_Depth(tuned)
            return Formant_Store_Evolved(self.__m_folder, tuned, (mean, std), score, note)
        except Exception:
            raise
        finally:
            pass
