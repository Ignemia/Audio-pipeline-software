"""Keeps every GRU of a training for the window, as a drawing with its error."""

import io
import json
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_gradient_trainer.utils import Formant_Gru_View
from tools.vad_training.gru_child import GruChild
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.torch_module_host import TorchModuleHost


class CandidateLog:
    """One small file per network in the run's folder "candidates", for runs that keep all, and
    beside it the network's values, by which it can be measured.
    """

    FOLDER: str = "candidates"
    VALUES: str = ".pt"
    HOME: str = "file"  # in a network that was read: where its values are, if they were kept

    def __init__(self, folder: Path) -> None:
        """Bind a run's folder."""
        try:
            self.__m_run: Path = Path(folder)
        except Exception as exc:
            raise RuntimeError("Failed to initialize CandidateLog") from exc
        finally:
            pass

    def m_write(self, generation: int, children: list[GruChild]) -> bool:
        """Keep a generation, when the run keeps every network."""
        try:
            if not (self.__m_run / PopulationLog.KEEP_ALL).is_file():
                return False
            home = self.__m_run / self.FOLDER
            home.mkdir(parents=True, exist_ok=True)
            for place, child in enumerate(children, 1):
                note = {"kind": "gru", "generation": generation, "place": place,
                        "error": round(float(child.m_error), 4), "origin": child.m_origin,
                        "dev_auc": 0.0, "facts": {}}  # only the error is measured here
                view = Formant_Gru_View(
                    child.m_values["gru"], child.m_values["head"], note,
                    child.m_values.get("traits", 0),
                )
                path = home / f"{generation:04d}-{place:02d}.json"
                self.s_Keep(path.with_suffix(self.VALUES), child)
                EvolutionRunFolder.s_Write(path, json.dumps({**view, **note}).encode("utf-8"))
            return True
        except Exception as exc:  # the training is worth more than its log
            AppLog.s_Failed(exc, f"generation {generation} was not kept")
            return False
        finally:
            pass

    @staticmethod
    def s_Keep(path: Path, child: GruChild) -> bool:
        """Keep the values of a network; how the sound is scaled is with the best one."""
        try:
            values = {part: {name: value.detach().cpu() for name, value in
                             child.m_values[part].items()} for part in ("gru", "head")}
            if "traits" in child.m_values:
                values["traits"] = child.m_values["traits"]
            buffer = io.BytesIO()
            TorchModuleHost().m_require("torch").save(values, buffer)
            return EvolutionRunFolder.s_Write(path, buffer.getvalue()).is_file()
        except Exception:
            raise
        finally:
            pass

    def m_read(self) -> list[dict[str, Any]]:
        """Return every kept network with its drawing, the oldest first."""
        try:
            found = []
            for path in sorted((self.__m_run / self.FOLDER).glob("*.json")):
                try:
                    values = path.with_suffix(self.VALUES)
                    found.append({**json.loads(EvolutionRunFolder.s_Read(path)),
                                  self.HOME: str(values) if values.is_file() else ""})
                except (OSError, ValueError) as exc:
                    AppLog.s_Expected(exc, None)
                    continue  # just being written
            return found
        except OSError as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass
