"""Keeps every GRU of a training for the window, as a drawing with its error."""

import json
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_gradient_trainer.utils import Formant_Gru_View
from tools.vad_training.gru_child import GruChild
from tools.vad_training.population_log import PopulationLog


class CandidateLog:
    """One small file per network in the run's folder "candidates", for runs that keep all."""

    FOLDER: str = "candidates"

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
                view = Formant_Gru_View(child.m_values["gru"], child.m_values["head"], note)
                path = home / f"{generation:04d}-{place:02d}.json"
                EvolutionRunFolder.s_Write(path, json.dumps({**view, **note}).encode("utf-8"))
            return True
        except Exception as exc:  # the training is worth more than its log
            print(f"generation {generation} was not kept: {exc}", flush=True)
            return False
        finally:
            pass

    def m_read(self) -> list[dict[str, Any]]:
        """Return every kept network with its drawing, the oldest first."""
        try:
            found = []
            for path in sorted((self.__m_run / self.FOLDER).glob("*.json")):
                try:
                    found.append(json.loads(EvolutionRunFolder.s_Read(path)))
                except (OSError, ValueError):
                    continue  # just being written
            return found
        except OSError:
            return []
        finally:
            pass
