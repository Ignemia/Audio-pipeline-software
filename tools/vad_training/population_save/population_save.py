"""The whole population on disk, so that a training can be ended at any moment."""

from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.torch_module_host import TorchModuleHost


class PopulationSave:
    """Saves after every generation and keeps the newest ones."""

    PREFIX: str = "checkpoint-"
    KEPT: int = 2  # the newest is damaged when the training is ended while it saves

    @staticmethod
    def s_Keep(population: Any, folder: Path) -> int:
        """Save the population as it is now; returns how many earlier ones were deleted."""
        try:
            neat = TorchModuleHost().m_require("neat")
            writer = neat.Checkpointer(1, filename_prefix=str(folder / PopulationSave.PREFIX))
            writer.save_checkpoint(
                population.config, population.population, population.species, population.generation)
            files = sorted(folder.glob(f"{PopulationSave.PREFIX}*"), key=PopulationSave.s_Number)
            for path in files[: -PopulationSave.KEPT]:
                path.unlink(missing_ok=True)
            return max(0, len(files) - PopulationSave.KEPT)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Number(path: Path) -> int:
        """Return the generation in the name of a file."""
        try:
            return int(path.name.removeprefix(PopulationSave.PREFIX))
        except ValueError as exc:
            return AppLog.s_Expected(exc, -1)  # not one of ours: counts as the oldest
        finally:
            pass
