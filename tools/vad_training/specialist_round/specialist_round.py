"""Trains four specialists, joins them and makes the result smaller."""

import json
import pickle
import subprocess
import time
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode, VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_gradient_trainer.utils import Formant_Store_Evolved
from tools.vad_training.formant_tensor_data import FormantTensorData
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gpu_governor import GpuGovernor
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.specialist_exam import SpecialistExam
from tools.vad_training.specialist_founder import SpecialistFounder
from tools.vad_training.specialist_joiner import SpecialistJoiner
from tools.vad_training.specialist_readout import SpecialistReadout
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.specialist_slimmer import SpecialistSlimmer
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import (
    Queue_Beat,
    Queue_Claim,
    Queue_Close,
    Queue_Has_Room,
    Queue_Keep_Awake,
    Queue_Read,
    Queue_Spawn,
)
from tools.vad_training.training_settings import TrainingSettings


class SpecialistRound:
    """Lives in <runs>/specialists, so nothing of the normal rounds is touched.

    Every specialist is a HYBRID run with its own question. When all four have finished, one more
    process joins them ("joined") and evolves the result smaller ("small"). A stopped round goes
    on where it was; after a complete one the next start begins a new round.
    """

    FOLDER: str = TrainingRunQueue.SPECIALISTS
    ORDER: tuple[VoiceKind, ...] = (
        VoiceKind.SPEECH, VoiceKind.WHISPER, VoiceKind.SINGING, VoiceKind.NONE,
    )
    NOISE: str = "noise"
    JOINED: str = "joined"
    SMALL: str = "small"
    EXAM: str = "exam.json"
    FOUNDER: str = "founder.pkl"
    MINUTES: float = 30.0
    RUNNERS: int = 3
    ATTEMPTS: int = 2  # a run that crashed starts once more
    FIT_SCENES: int = 1024
    BUSY: str = "The normal rounds are training. Stop them first: both together are too much."

    def __init__(self, store: EvolutionRunStore, data_dir: Path) -> None:
        """Bind the normal runs, whose best network and rules are used, and the scenes."""
        try:
            self.__m_store: EvolutionRunStore = store
            self.__m_data: Path = Path(data_dir).resolve()
            self.m_root: Path = store.m_root.resolve() / self.FOLDER
            self.__m_own: EvolutionRunStore = EvolutionRunStore(self.m_root)
            self.__m_repo: Path = Path(__file__).resolve().parents[3]
            self.__m_active: dict[str, subprocess.Popen[bytes]] = {}
            self.__m_tries: dict[str, int] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpecialistRound") from exc
        finally:
            pass

    @staticmethod
    def s_Name(kind: VoiceKind) -> str:
        """Return the name of a specialist in folders and commands."""
        try:
            return SpecialistRound.NOISE if kind == VoiceKind.NONE else kind.name.lower()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Kind(name: str) -> VoiceKind:
        """Return the sound for such a name."""
        try:
            return next(kind for kind in VoiceKind if SpecialistRound.s_Name(kind) == name)
        except StopIteration as exc:
            raise ValueError(f"there is no specialist for '{name}'") from exc
        finally:
            pass

    def m_plan(self, minutes: float) -> bool:
        """Plan a round when there is none or the last one is complete; False when one goes on."""
        try:
            number = self.__m_own.m_get_round() if self.m_specialists() else 0
            if number and self.m_result(self.SMALL)["state"] != "finished":
                return False
            number += 1
            runs = [
                {"name": self.s_Name(kind).capitalize(), "kind": "hybrid", "seed": seed,
                 "folder": f"round{number}/{self.s_Name(kind)}", "minutes": minutes}
                for seed, kind in enumerate(self.ORDER)
            ]
            document = {"round": number, "phases": [{"name": "Specialists", "runs": runs}]}
            self.m_root.mkdir(parents=True, exist_ok=True)
            SpecialistRule.s_Make(TrainingRating.s_Load(self.__m_store.m_root)).m_save(self.m_root)
            path = self.m_root / EvolutionRunStore.PHASES_FILE
            EvolutionRunFolder.s_Write(path, json.dumps(document, indent=1).encode("utf-8"))
            return True
        except Exception as exc:
            raise ValueError(f"no round can be planned: {exc}") from exc
        finally:
            pass

    def m_specialists(self) -> list[dict[str, Any]]:
        """Return what the window shows for the four; empty before the first round."""
        try:
            if not (self.m_root / EvolutionRunStore.PHASES_FILE).is_file():
                return []
            rows = [row for _, group in self.__m_own.m_read_phases() for row in group]
            for row in rows:
                path = Path(row["folder"]) / self.EXAM
                row["exam"] = json.loads(path.read_text("utf-8")) if path.is_file() else None
            return rows
        except (OSError, ValueError):
            return []
        finally:
            pass

    def m_result(self, name: str) -> dict[str, Any]:
        """Return the row of the joined or of the small network, rated by the user's rule."""
        try:
            folder = self.m_root / f"round{self.__m_own.m_get_round()}" / name
            title = "Joined, complete" if name == self.JOINED else "Joined, smaller"
            return self.__m_store.m_read_run({
                "name": title, "folder": str(folder), "kind": "hybrid", "minutes": self.m_minutes(),
            })
        except Exception:
            raise
        finally:
            pass

    def m_minutes(self) -> float:
        """Return how long each specialist of this round trains, and as long the smaller network."""
        try:
            plan = self.__m_own.m_read_plan() if self.m_root.is_dir() else []
            runs = [run for phase in plan for run in phase["runs"]]
            return float(runs[0]["minutes"]) if runs else self.MINUTES
        except (KeyError, TypeError, ValueError):
            return self.MINUTES
        finally:
            pass

    def m_is_active(self) -> bool:
        """True while the round's process is at work."""
        try:
            state = Queue_Read(self.m_root / TrainingRunQueue.STATE_FILE)
            silent = time.time() - float(state.get("updated", 0.0))
            return silent < TrainingRunQueue.ALIVE_SECONDS
        except (TypeError, ValueError):
            return False
        finally:
            pass

    def m_start(self, runners: int, minutes: float) -> str:
        """Window: start or continue a round; returns why not, or an empty text."""
        try:
            if self.m_is_active():
                return "The specialists are training already."
            rows = [row for _, group in self.__m_store.m_read_phases() for row in group]
            if TrainingRunQueue(self.__m_store, self.__m_data).m_is_active() or any(
                row["state"] in ("running", "paused") for row in rows
            ):
                return self.BUSY
            if ChampionSeeder(self.__m_store).m_find("evolved") is None:
                return "Train NEAT or HYBRID first: the specialists start from the best network."
            self.m_plan(minutes)
            EvolutionRunFolder.s_Delete(self.m_root / TrainingRunQueue.STOP_FILE)
            Queue_Beat(self.m_root / TrainingRunQueue.STATE_FILE)  # active from now on
            with open(self.m_root / "queue.log", "ab") as log:
                Queue_Spawn(self.__m_command("specialists", "--runners", str(runners)),
                            self.__m_repo, log)
            return ""
        except Exception as exc:
            return f"Could not start: {exc}"
        finally:
            pass

    def m_stop(self) -> bool:
        """Let every run save itself and end the round's process."""
        try:
            (self.m_root / TrainingRunQueue.STOP_FILE).write_text("stop", encoding="utf-8")
            for row in (*self.m_specialists(), self.m_result(self.JOINED),
                        self.m_result(self.SMALL)):
                if row["state"] in ("running", "paused") or row["folder"] in self.__m_active:
                    link = EvolutionRunFolder(Path(row["folder"]))
                    link.m_send_command(link.STOP, "you stopped the specialists")
            return True
        except OSError:
            return False
        finally:
            pass

    def __m_command(self, command: str, *more: str) -> list[str]:
        """Return the command line of one of this round's processes."""
        try:
            return [TrainingRunQueue.s_Python(), str(self.__m_repo / TrainingRunQueue.CLI),
                    command, "--data", str(self.__m_data), "--run",
                    str(self.__m_store.m_root.resolve()), *more]
        except Exception:
            raise
        finally:
            pass

    def m_run(self, runners: int) -> int:
        """The round's process: train, join, make smaller; returns the exit code."""
        state, mine = self.m_root / TrainingRunQueue.STATE_FILE, False
        try:
            mine = Queue_Claim(state, TrainingRunQueue.ALIVE_SECONDS)
            if not mine:
                print("the specialists are training already")
                return 1
            Queue_Keep_Awake()
            values = RoundClock(self.__m_store).m_get()
            governor = GpuGovernor()
            governor.m_set_limit(values[RoundClock.CARD] / 100.0)
            while True:
                Queue_Beat(state, sorted(self.__m_active))
                self.__m_close_ended()
                if (self.m_root / TrainingRunQueue.STOP_FILE).is_file():
                    self.m_stop()
                    if not self.__m_active:
                        return 0
                    time.sleep(TrainingRunQueue.CHECK_SECONDS)
                    continue
                due = self.__m_due(runners)
                if due is None and not self.__m_active:
                    return 0 if self.m_result(self.SMALL)["state"] == "finished" else 1
                if due is not None and Queue_Has_Room(governor, due, self.__m_active, values):
                    self.__m_begin(due)
                time.sleep(TrainingRunQueue.CHECK_SECONDS)
        except Exception as exc:
            print(f"the specialists failed: {exc}", flush=True)
            return 1
        finally:
            if mine:
                EvolutionRunFolder.s_Delete(state)

    def __m_close_ended(self) -> bool:
        """Forget processes that have ended; one that crashed no longer counts as training."""
        try:
            for folder in [name for name, run in self.__m_active.items() if run.poll() is not None]:
                del self.__m_active[folder]
                Queue_Close(Path(folder))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_due(self, runners: int) -> dict[str, Any] | None:
        """Return what starts next: a specialist, or joining once all four have finished."""
        try:
            if len(self.__m_active) >= max(1, runners):
                return None
            rows = self.m_specialists()
            for row in rows:
                if row["state"] != "finished" and self.__m_may_start(row):
                    return row
            if self.__m_active or any(row["state"] != "finished" for row in rows):
                return None
            small = self.m_result(self.SMALL)
            return small if small["state"] != "finished" and self.__m_may_start(small) else None
        except Exception:
            raise
        finally:
            pass

    def __m_may_start(self, row: dict[str, Any]) -> bool:
        """True for a run that is not at work and has not failed too often."""
        try:
            folder = row["folder"]
            return folder not in self.__m_active and self.__m_tries.get(folder, 0) < self.ATTEMPTS
        except Exception:
            raise
        finally:
            pass

    def __m_begin(self, row: dict[str, Any]) -> bool:
        """Start the process of a specialist, or the one that joins them."""
        try:
            folder = Path(row["folder"])
            self.__m_tries[row["folder"]] = self.__m_tries.get(row["folder"], 0) + 1
            folder.mkdir(parents=True, exist_ok=True)
            EvolutionRunFolder(folder).m_take_commands()  # nothing old may stop a new start
            command = self.__m_command("join")
            if folder.name != self.SMALL:
                self.__m_prepare(folder, row["spec"])
                command = [
                    *self.__m_command("gradient", "--kind", "hybrid", "--target", folder.name),
                    "--seed", str(row["spec"]["seed"]), "--genome", str(folder / self.FOUNDER),
                ]
                command[command.index("--run") + 1] = str(folder)
            with open(folder.with_suffix(".log"), "ab") as log:
                self.__m_active[row["folder"]] = Queue_Spawn(command, self.__m_repo, log)
            print(f"{row['name']} starts", flush=True)
            return True
        except Exception as exc:
            print(f"{row['name']} could not start: {exc}", flush=True)
            return False
        finally:
            pass

    def __m_prepare(self, folder: Path, spec: dict[str, Any]) -> bool:
        """Give a new specialist its rule, its settings and the network it starts from."""
        try:
            if (folder / self.FOUNDER).is_file():
                return False  # it goes on with what it began with
            TrainingRating.s_Load(self.m_root).m_save(folder)
            plan = TrainingSettings.s_Load(self.__m_store.m_root, "hybrid")
            plan.m_change({"minutes": spec["minutes"], "generations": 0, "imitation": 0})
            plan.m_save(folder)
            leader = ChampionSeeder(self.__m_store).m_find("evolved")
            if leader is None:
                raise ValueError("there is no network to start from")
            source = Path(leader["file"])
            best = EvolutionRunFolder(source.parent).m_read_file(source.name)
            founder = SpecialistFounder.s_Make(best, self.s_Kind(folder.name))
            EvolutionRunFolder.s_Write(folder / self.FOUNDER, pickle.dumps(founder))
            print(f"{folder.name} starts from {leader['name']}", flush=True)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_join(self) -> ServiceResult[str]:
        """Join the four, keep the complete network and evolve a smaller one; returns its file."""
        folder = self.m_root / f"round{self.__m_own.m_get_round()}"
        small = folder / self.SMALL
        try:
            torch = TorchModuleHost().m_require("torch")
            data = FormantTensorData(
                FormantFeatureStore(self.__m_data / "features"), torch, near=False
            )
            parts = {kind: EvolutionRunFolder(folder / self.s_Name(kind)).m_read_genome()
                     for kind in VoiceKind}
            parts = {kind: part for kind, part in parts.items() if part is not None}
            rule = TrainingRating.s_Load(self.__m_store.m_root)
            joined = EvolutionRunFolder(folder / self.JOINED).m_read_genome()
            if joined is None:
                joined = self.__m_put_together(torch, data, parts, rule, folder)
            rule.m_save(small)
            plan = TrainingSettings.s_Load(self.__m_store.m_root, "hybrid")
            plan.m_change({"minutes": self.m_minutes(), "generations": 0})
            plan.m_save(small)
            slimmer = SpecialistSlimmer(torch, data, rule, small)
            if slimmer.m_slim(joined, self.m_minutes()) is None:
                return ServiceResult.s_Ok("", "stopped")
            return ServiceResult.s_Ok(str(small / "best_model.json"), "joined and made smaller")
        except Exception as exc:
            EvolutionRunFolder(small).m_write_status(state="failed")
            return ServiceResult.s_Err(f"The specialists were not joined: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_put_together(
        self, torch: Any, data: FormantTensorData, parts: dict[VoiceKind, Any],
        rule: TrainingRating, folder: Path,
    ) -> Any:
        """Examine the four, find how their answers count, and store the complete network."""
        try:
            if len(parts) < len(VoiceKind):
                missing = [self.s_Name(kind) for kind in VoiceKind if kind not in parts]
                raise ValueError(f"no network yet for {', '.join(missing)}")
            network = EvolvedTorchNetwork(
                torch, [parts[kind] for kind in VoiceKind], K.BAND_COUNT, data.m_device
            )
            answers: dict[str, np.ndarray] = {}
            for split in ("train", "dev"):
                features = data.m_get(split)[0][: self.FIT_SCENES].to(data.m_device).float()
                with torch.no_grad():
                    answers[split] = network.m_forward(features).cpu().numpy()
            labels = data.m_get("dev")[1].cpu().numpy()[: self.FIT_SCENES]
            for place, kind in enumerate(VoiceKind):
                exam = SpecialistExam.s_Measure(answers["dev"][place], labels, kind)
                path = folder / self.s_Name(kind) / self.EXAM
                EvolutionRunFolder.s_Write(path, json.dumps(exam, indent=1).encode("utf-8"))
                print(f"{self.s_Name(kind)}: {exam['right']:.1%} right", flush=True)
            _, kinds, targets = (part[: self.FIT_SCENES].cpu().numpy()
                                 for part in data.m_get("train"))
            setting = SpecialistReadout.s_Fit(
                np.moveaxis(answers["train"][..., N.OPEN], 0, -1), kinds, targets, rule
            )
            wanted = data.m_get("train")[2].cpu().numpy()
            known = np.isfinite(wanted)
            bands = np.where(known, wanted, 0.0).sum(axis=0) / np.maximum(1, known.sum(axis=0))
            joined = SpecialistJoiner.s_Join(parts, setting, bands)
            target = folder / self.JOINED
            target.mkdir(parents=True, exist_ok=True)
            slimmer = SpecialistSlimmer(torch, data, rule, target)
            facts = {**slimmer.m_measure([joined])[0], **Population_Size(joined)}
            loss, opening = 1.0 - rule.m_quality(facts), TrainingRating.s_Opening(facts)
            depth = LayerDepthBuilder.s_Depth(joined)
            note = {"kind": "hybrid", "dev_auc": opening, "hidden_layers": depth}
            Formant_Store_Evolved(target, joined, data.m_scale, loss, note)
            record = {"generation": 0, "best_dev_loss": loss, "dev_loss": loss, "dev_auc": opening,
                      "nodes": len(joined.nodes), "links": facts["links"], "layers": depth,
                      "batch_loss": loss, "seconds": 0.0, "liked": False}
            history = target / EvolutionRunStore.HISTORY_FILE
            EvolutionRunFolder.s_Write(history, (json.dumps(record) + "\n").encode("utf-8"))
            EvolutionRunFolder(target).m_write_status(
                state="finished", kind="hybrid", facts=facts, setting=setting
            )
            print(f"joined: {facts['neurons']} neurons, {facts['links']} links, rating "
                  f"{rule.m_rate(facts):.4f}", flush=True)
            return joined
        except Exception:
            raise
        finally:
            pass
