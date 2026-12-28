"""Makes the generations of runs readable that trained before every generation was logged."""

from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_neat_trainer.utils import Formant_Restore
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.torch_module_host import TorchModuleHost


class PopulationImporter:
    """Such a run kept the winner of every generation, and NEAT its population every 10.

    In a stored population only the networks that lived on have a result, about a fifth; the
    others were just born and are left out. Parents were not recorded. What is found is written as
    ordinary log pages, so it is read from the slow files only once.
    """

    NOTE: str = "imported.txt"  # in the log's folder: this log is not complete

    def __init__(self, folder: Path) -> None:
        """Bind a run's folder."""
        try:
            self.__m_link: EvolutionRunFolder = EvolutionRunFolder(folder)
            self.__m_log: PopulationLog = PopulationLog(folder)
        except Exception as exc:
            raise RuntimeError("Failed to initialize PopulationImporter") from exc
        finally:
            pass

    @staticmethod
    def s_IsImported(folder: Path) -> bool:
        """True for a log that was put together from an older run's files."""
        try:
            return (Path(folder) / PopulationLog.FOLDER / PopulationImporter.NOTE).is_file()
        except OSError as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    def m_import(self, records: list[dict[str, Any]]) -> int:
        """Write the pages of an ended run without a log; returns how many."""
        try:
            if self.__m_log.m_list():
                return 0
            pages: dict[int, dict[int, tuple[Any, int]]] = {}
            for path in self.__m_link.m_path.glob("checkpoint-*"):
                self.__m_read_population(path, pages)
            for record in records:
                number = int(record.get("generation", -1))
                genome = self.__m_link.m_read_genome(number) if number >= 0 else None
                if genome is None:
                    continue
                if genome.fitness is None:
                    genome.fitness = -float(record.get("batch_loss", record["dev_loss"]))
                mark = PopulationLog.MINE if record.get("hand_made") else 0
                mark += PopulationLog.LIKED if record.get("liked") else 0
                known = pages.setdefault(number, {})
                known[genome.key] = (genome, mark | known.get(genome.key, (None, 0))[1])
            count = 0
            for number in sorted(pages):
                members = [genome for genome, _ in pages[number].values()]
                marks = {key: mark for key, (_, mark) in pages[number].items()}
                count += self.__m_log.m_write(number, members, {"parents": {}, "mark": marks})
            if count:
                note = self.__m_link.m_path / PopulationLog.FOLDER / self.NOTE
                note.write_text("Winners and every tenth population only.", encoding="utf-8")
            return count
        except Exception as exc:
            AppLog.s_Failed(exc, f"{self.__m_link.m_path.name} has no readable generations")
            return 0
        finally:
            pass

    def __m_read_population(
        self, path: Path, pages: dict[int, dict[int, tuple[Any, int]]]
    ) -> bool:
        """Add the networks with a result from one stored population to their generation."""
        try:
            neat = TorchModuleHost().m_require("neat")
            stored = Formant_Restore(neat.Checkpointer.restore_checkpoint, path)
            rules = stored.config.reproduction_config
            lineage = getattr(rules, "guided_lineage", None) or set()
            liked = getattr(rules, "guided_liked", None) or {}
            family = set().union(*(like["family"] for like in liked.values() if like["liked"]))
            page = pages.setdefault(int(stored.generation) - 1, {})
            for key, genome in stored.population.items():
                if genome.fitness is None:
                    continue
                mark = PopulationLog.MINE if key in lineage else 0
                page[key] = (genome, mark + (PopulationLog.LIKED if key in family else 0))
            return True
        except Exception as exc:
            AppLog.s_Failed(exc, f"{path.name} cannot be read")
            return False
        finally:
            pass
