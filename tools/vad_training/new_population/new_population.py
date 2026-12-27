"""The population that a NEAT run begins with, before earlier networks join it."""

from pathlib import Path
from typing import Any

from tools.vad_training.first_population import FirstPopulation
from tools.vad_training.formant_neat_trainer.utils import (
    Formant_Guided_Type,
    Formant_Write_Settings,
)
from tools.vad_training.torch_module_host import TorchModuleHost


class NewPopulation:
    """All its networks are random; FirstPopulation may say what they look like."""

    @staticmethod
    def s_Make(neat: Any, folder: Path, count: int) -> Any:
        """Return so many networks; the settings of neat are written into the folder."""
        try:
            settings = Formant_Write_Settings(folder / "neat.cfg", count)
            genomes = TorchModuleHost().m_require("tools.vad_training.formant_genome")
            config = neat.Config(
                genomes.FormantGenome, Formant_Guided_Type(), neat.DefaultSpeciesSet,
                neat.DefaultStagnation, str(settings))
            told = FirstPopulation.s_Read(folder)
            if told is not None:
                setattr(config.genome_config, FirstPopulation.PLACE, told)
            return neat.Population(config)
        except Exception as exc:
            raise ValueError(f"no new population: {exc}") from exc
        finally:
            pass
