"""Builds the start of a GRU run from the best GRU and the best evolved networks."""

import pickle
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.champion_seeder.utils import Champion_Grow_Gru
from tools.vad_training.gru_converter import GruConverter
from tools.vad_training.teacher_judge import TeacherJudge


class GruFounder:
    """The best GRU stays whole. Beside it work a NEAT and a HYBRID network, fitted onto units of
    their own; every unit left over is random. Together they answer half and half.
    """

    FILE: str = "networks.pkl"  # in the run's folder: the candidates of each method, best first
    OWN: float = 0.5  # what the best GRU says about an output that others know too
    WORST: float = 0.10  # part of its rating a network may lose on the way
    LAYERS: int = 2

    def __init__(self, torch: Any, judge: TeacherJudge) -> None:
        """Bind the rule that decides whether a converted network is still as good."""
        try:
            self.__m_torch: Any = torch
            self.__m_judge: TeacherJudge = judge
        except Exception as exc:
            raise RuntimeError("Failed to initialize GruFounder") from exc
        finally:
            pass

    def m_build(self, stored: dict[str, Any], folder: Path, units: int) -> dict[str, Any] | None:
        """Return the joined GRU, or None when nothing fits beside the best one."""
        try:
            path = Path(folder) / self.FILE
            depth = sum(1 for name in stored["gru"] if name.startswith("weight_ih"))
            if not path.is_file() or depth != self.LAYERS:
                return None
            parts, driven = [stored], []
            for kind, genomes in pickle.loads(path.read_bytes()).items():  # our own file
                room = units - sum(part["head"]["weight"].shape[1] for part in parts)
                found = self.__m_fit(kind, genomes, room)
                if found is not None:
                    parts.append(found[0])
                    driven.append({ends[1] for ends, link in found[1].connections.items()
                                   if link.enabled})
            if len(parts) == 1:
                return None
            shares = np.zeros((len(parts), N.OUTPUT_COUNT))
            for output in range(N.OUTPUT_COUNT):  # who has no link to an output says nothing
                known = [place for place, outputs in enumerate(driven, 1) if output in outputs]
                shares[known, output] = (1.0 - self.OWN) / max(1, len(known))
                shares[0, output] = 1.0 - shares[1:, output].sum()
            whole = GruConverter.s_Beside(self.__m_torch, parts, shares)
            return Champion_Grow_Gru(self.__m_torch, whole, units, self.LAYERS)
        except Exception as exc:
            print(f"the evolved networks cannot join this GRU: {exc}", flush=True)
            return None
        finally:
            pass

    def __m_fit(
        self, kind: str, genomes: list[Any], room: int
    ) -> tuple[dict[str, Any], Any] | None:
        """Return the first network that fits and keeps its rating: as a GRU and as it was."""
        try:
            for genome in genomes:
                opened = self.__m_judge.m_open(genome)
                values = GruConverter.s_FromEvolved(self.__m_torch, opened)
                before = self.__m_judge.m_rule.m_rate(self.__m_judge.m_facts([opened])[0])
                after = self.__m_judge.m_rate_gru(values)
                size = values["head"]["weight"].shape[1]
                good = size <= room and after > 0.0 and after >= (1.0 - self.WORST) * before
                print(f"{kind} network as {size} units: rating {before:.3f} -> {after:.3f}"
                      f"{'' if good else ', not used'}", flush=True)
                if good:
                    return values, opened
            return None
        except Exception:
            raise
        finally:
            pass
