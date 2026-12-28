"""Keeps the best network of every batch, from the moment the batch was tested."""

import pickle
from pathlib import Path
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.population_evaluator.utils import Population_Size


class BatchLog:
    """One file per generation in the run's folder "batches", replaced after every batch.

    It holds a list with one dict per tested batch: error, neurons, links, tested and network.
    """

    FOLDER: str = "batches"

    def __init__(self, folder: Path, generation: int) -> None:
        """Begin a generation of the run in a folder."""
        try:
            self.__m_path: Path = self.s_Path(folder, generation)
            self.__m_pages: list[dict[str, Any]] = []
        except Exception as exc:
            raise RuntimeError("Failed to initialize BatchLog") from exc
        finally:
            pass

    def m_add(self, networks: list[Any], errors: Any) -> bool:
        """Keep the best network of the next batch."""
        try:
            place = int(np.argmin(errors))
            self.__m_pages.append({
                "error": round(float(errors[place]), 4), "tested": len(networks),
                **Population_Size(networks[place]), "network": networks[place],
            })
            self.__m_path.parent.mkdir(parents=True, exist_ok=True)
            EvolutionRunFolder.s_Write(self.__m_path, pickle.dumps(self.__m_pages))
            return True
        except Exception as exc:  # the training is worth more than its display
            AppLog.s_Failed(exc, "the batch's best network is not kept")
            return False
        finally:
            pass

    @staticmethod
    def s_Path(folder: Path, generation: int) -> Path:
        """Return the file of a generation."""
        try:
            return Path(folder) / BatchLog.FOLDER / f"{generation:06d}.pkl"
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Read(folder: Path, generation: int) -> list[dict[str, Any]]:
        """Return the tested batches of a generation; empty when they were not kept."""
        try:
            return list(pickle.loads(EvolutionRunFolder.s_Read(
                BatchLog.s_Path(folder, generation))))  # our own file
        except (OSError, EOFError, pickle.UnpicklingError, TypeError) as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass

    @staticmethod
    def s_Sizes(folder: Path, generation: int) -> list[list[int]]:
        """Return neurons and connections of every batch's best network."""
        try:
            return [[int(page["neurons"]), int(page["links"])]
                    for page in BatchLog.s_Read(folder, generation)]
        except (KeyError, TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass
