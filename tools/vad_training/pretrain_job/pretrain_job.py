"""One pretraining in the background, from the click in the window to the insertion."""

import copy
import os
import pickle
import subprocess
import time
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.design_pretrainer import DesignPretrainer
from tools.vad_training.design_store import DesignStore
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.quiet_window import QuietWindow
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_run_queue import TrainingRunQueue


class PretrainJob:
    """The work is its own process, so the window may be closed; one job at a time.

    A job lives in <runs>/designs/pretraining/<number>: job.pkl (what to do), status.json (how far
    it is) and the log. The orders are the requests that Send would have made at once.
    """

    FOLDER: str = "designs/pretraining"
    ORDER: str = "job.pkl"
    LOG: str = "pretraining.log"
    FOUND: str = "networks.pkl"
    CLI: str = "tools/vad_training/formant_training_cli/__init__.py"
    SILENT_SECONDS: float = 60.0

    def __init__(self, root: Path, data_dir: Path) -> None:
        """Bind the folder with all runs and the one with the training data."""
        try:
            self.__m_root: Path = Path(root).resolve()
            self.__m_data: Path = Path(data_dir).resolve()
        except Exception as exc:
            raise RuntimeError("Failed to initialize PretrainJob") from exc
        finally:
            pass

    def m_start(
        self, design: dict[str, Any], orders: list[tuple[str, ManualChildRequest]],
        generations: int,
    ) -> bool:
        """Window: start the process; raises ValueError while another one works."""
        try:
            if self.m_read().get("state") == "running":
                raise ValueError("Another design is being pretrained. Wait for it or cancel it.")
            folder = self.__m_root / self.FOLDER / f"{time.time_ns():020d}"
            folder.mkdir(parents=True)
            job = {"design": design, "orders": orders, "generations": generations}
            (folder / self.ORDER).write_bytes(pickle.dumps(job))
            EvolutionRunFolder(folder).m_write_status(
                state="running", generation=0, wanted=generations
            )
            repo = Path(__file__).resolve().parents[3]
            command = [
                TrainingRunQueue.s_Python(), str(repo / self.CLI), "pretrain",
                "--data", str(self.__m_data), "--run", str(folder),
            ]
            with open(folder / self.LOG, "ab") as log:
                self.__m_spawn(command, repo, log)
            return True
        except (OSError, ValueError):
            raise
        finally:
            pass

    def __m_spawn(self, command: list[str], repo: Path, log: Any) -> bool:
        """Start the process without a console window."""
        try:
            subprocess.Popen(
                command, cwd=str(repo), stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                env={**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"},
                creationflags=QuietWindow.BACKGROUND,
            )
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_newest(self) -> Path | None:
        """Return the folder of the latest job."""
        try:
            folders = sorted((self.__m_root / self.FOLDER).glob("*/"))
            return folders[-1] if folders else None
        except OSError as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    def m_read(self) -> dict[str, Any]:
        """Window: return the status of the latest job; empty when there was none."""
        try:
            folder = self.__m_newest()
            if folder is None:
                return {}
            status = EvolutionRunFolder(folder).m_read_status()
            silent = time.time() - float(status.get("updated", 0.0))
            if status.get("state") == "running" and silent > self.SILENT_SECONDS:
                status.update(state="failed", text="The pretraining ended unexpectedly.")
            return status
        except Exception as exc:
            return AppLog.s_Handled(exc, {})
        finally:
            pass

    def m_results(self) -> dict[str, Any]:
        """Window: return what the latest finished job found: design, networks, start, sent."""
        try:
            folder = self.__m_newest()
            status = self.m_read()
            if folder is None or status.get("state") != "finished":
                return {}
            job = pickle.loads((folder / self.ORDER).read_bytes())  # our own files
            networks = pickle.loads((folder / self.FOUND).read_bytes())
            copies = {order.m_copies for _, order in job["orders"]}
            runners = ", ".join(name for name, _ in job["orders"])
            count = f"{min(copies)} cop{'y' if min(copies) == 1 else 'ies'}" if copies else ""
            return {
                "design": job["design"], "networks": networks, "start": status.get("before"),
                "sent": f"Sent to {runners}, {count} of it to each. {status.get('text', '')}",
            }
        except (OSError, KeyError, pickle.UnpicklingError) as exc:  # from before they were kept
            return AppLog.s_Expected(exc, {})
        finally:
            pass

    def m_cancel(self) -> bool:
        """Window: end the job; nothing is inserted."""
        try:
            folder = self.__m_newest()
            if folder is None or self.m_read().get("state") != "running":
                return False
            link = EvolutionRunFolder(folder)
            return link.m_send_command(link.STOP, "you cancelled it")
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_work(self, folder: Path) -> int:
        """Process: pretrain the design of a job and insert the best networks; 0 on success."""
        link = EvolutionRunFolder(folder)
        try:
            job = pickle.loads((Path(folder) / self.ORDER).read_bytes())  # our own file
            design = job["design"]
            trainer = DesignPretrainer(
                FormantFeatureStore(self.__m_data / "features"),
                TrainingRating.s_Load(self.__m_root), time.time_ns() % 2**31,
            )

            def Step(generation: int, best: float, start: float) -> bool:
                """Report a generation; False when the user cancelled."""
                if any(command == link.STOP for command, _ in link.m_take_commands()):
                    return False
                print(f"generation {generation}: error {best:.3f}, design {start:.3f}", flush=True)
                return link.m_write_status(
                    state="running", generation=generation, error=best, start=start
                )

            found = trainer.m_run(design["genome"], job["generations"], Path(folder), Step)
            if not found:
                link.m_write_status(state="stopped", text="Cancelled, nothing was inserted.")
                return 0
            EvolutionRunFolder.s_Write(Path(folder) / self.FOUND, pickle.dumps(found))
            names = self.m_insert(design, found, job["orders"])
            before, after = trainer.m_get_errors()
            text = f"Pretrained: error {before:.3f} \u2192 {after:.3f}. "
            text += f"The {len(found)} best {names}"
            link.m_write_status(state="finished", text=text, before=before, after=after)
            print(text.encode("ascii", "replace").decode(), flush=True)
            return 0
        except Exception as exc:
            AppLog.s_Failed(exc, "pretraining failed")
            link.m_write_status(state="failed", text=f"The pretraining failed: {exc}")
            return 1
        finally:
            pass

    def m_insert(
        self, design: dict[str, Any], found: list[Any],
        orders: list[tuple[str, ManualChildRequest]],
    ) -> str:
        """Save every network as a design and send it as if Send was pressed for each of them."""
        try:
            store = DesignStore(self.__m_root)
            groups = EvolutionRunStore(self.__m_root).m_read_phases()
            rows = {row["name"]: row for _, group in groups for row in group}
            now, later = set(), set()
            for genome in reversed(found):  # the best one is on top of the list
                store.m_save(
                    genome, design["genome"], f"a pretrained design ({design['origin']})",
                    design["folder"], design.get("places"),
                )
            for genome in found:
                for name, order in orders:
                    request = copy.copy(order)
                    request.m_genome = genome
                    (now if store.m_send(rows[name], request) else later).add(name)
            parts = [f"join {', '.join(sorted(now))} now"] if now else []
            parts += [f"wait for the next start of {', '.join(sorted(later))}"] if later else []
            return " and ".join(parts) + "."
        except Exception as exc:
            raise ValueError(f"the networks could not be inserted: {exc}") from exc
        finally:
            pass
