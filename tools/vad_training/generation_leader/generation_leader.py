"""Shows the window the best network of a generation while the generation is still tested."""

import pickle
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder


class GenerationLeader:
    """One file in the run's folder, replaced after every tested part of a generation.

    The run's status says how many networks are tested. The file holds generation, tested, total,
    error and the network: evolved, or a GRU's drawing. The file of a complete generation stays
    until the next one has a first result.
    """

    FILE: str = "leader.pkl"

    def __init__(self, link: EvolutionRunFolder, generation: int, total: int) -> None:
        """Bind a run's folder, the generation's number and how many networks it has."""
        try:
            self.__m_link: EvolutionRunFolder = link
            self.__m_generation: int = generation
            self.__m_total: int = total
            self.__m_tested: int = 0
            self.__m_lead: float = float("inf")
            self.__m_best: tuple[float, Any] = (float("inf"), None)
            if total > 1:
                link.m_write_status(candidates=[0, total])
        except Exception as exc:
            raise RuntimeError("Failed to initialize GenerationLeader") from exc
        finally:
            pass

    def m_add(self, networks: list[Any], errors: Any, own_scenes: bool = False) -> bool:
        """Take in the results of a part.

        Parts with scenes of their own differ in difficulty: there the lead over the part's
        middle network decides, as it does when the generation is complete.
        """
        try:
            place = int(np.argmin(errors))
            lead = float(errors[place]) - (float(np.median(errors)) if own_scenes else 0.0)
            self.__m_tested += len(networks)
            if self.__m_total > 1:
                self.__m_link.m_write_status(candidates=[self.__m_tested, self.__m_total])
            if lead < self.__m_lead:
                self.__m_lead = lead
                self.__m_best = float(errors[place]), networks[place]
            page = {"generation": self.__m_generation, "tested": self.__m_tested,
                    "total": self.__m_total, "error": self.__m_best[0],
                    "network": self.__m_best[1]}
            EvolutionRunFolder.s_Write(self.__m_link.m_path / self.FILE, pickle.dumps(page))
            return True
        except Exception as exc:  # the training is worth more than its display
            AppLog.s_Failed(exc, "the generation's best network is not shown")
            return False
        finally:
            pass

    @staticmethod
    def s_Read(link: EvolutionRunFolder, newest: int = -1) -> dict[str, Any] | None:
        """Return the file's content; None without one or when it is older than newest."""
        try:
            page = link.m_read_file(GenerationLeader.FILE)
            return page if page is not None and page["generation"] >= newest else None
        except (KeyError, TypeError, AttributeError) as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass
