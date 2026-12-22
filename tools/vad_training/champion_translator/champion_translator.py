"""Teaches a NEAT-style network to imitate a GRU, so NEAT and HYBRID can build on it."""

import pickle
import random
from pathlib import Path
from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.enums import FormantModelKind
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_gradient_trainer import FormantGradientTrainer
from tools.vad_training.formant_neat_trainer.utils import (
    Formant_Guided_Type,
    Formant_Write_Settings,
)
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_settings import TrainingSettings


class ChampionTranslator:
    """Starts from a densely linked network and trains it on the GRU's answers and the rating."""

    NEURONS: int = 12  # about 500 values: room below the limit of 800 for evolution to add more
    BLANK: str = "blank.pkl"

    def __init__(self, store: FormantFeatureStore) -> None:
        """Bind the training data."""
        try:
            self.__m_store: FormantFeatureStore = store
        except Exception as exc:
            raise RuntimeError("Failed to initialize ChampionTranslator") from exc
        finally:
            pass

    def m_translate(self, gru_path: str, folder: Path, minutes: float = 5.0) -> ServiceResult[str]:
        """Write the translation into folder like a HYBRID run; returns its model file."""
        try:
            folder.mkdir(parents=True, exist_ok=True)
            blank = folder / self.BLANK
            blank.write_bytes(pickle.dumps(self.m_blank(folder)))
            plan = TrainingSettings("hybrid")
            plan.m_change({"minutes": minutes, "seeds": 0, "patience": 10_000, "excerpt": 3})
            plan.m_save(folder)
            trainer = FormantGradientTrainer(self.__m_store, folder)
            return trainer.m_train(FormantModelKind.HYBRID, 0, str(blank), gru_path)
        except Exception as exc:
            return ServiceResult.s_Err(f"Translation failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_blank(self, folder: Path) -> Any:
        """Return a network whose neurons hear every band, each other and reach every output."""
        try:
            neat = TorchModuleHost().m_require("neat")
            genomes = TorchModuleHost().m_require("tools.vad_training.formant_genome")
            config = neat.Config(
                genomes.FormantGenome, Formant_Guided_Type(), neat.DefaultSpeciesSet,
                neat.DefaultStagnation, str(Formant_Write_Settings(folder / "neat.cfg", 20)),
            )
            editor = GenomeEditor(next(iter(neat.Population(config).population.values())))
            genome = editor.m_get_genome()
            for key in [key for key in genome.nodes if key >= N.OUTPUT_COUNT]:
                editor.m_remove((key,))
            dice, hidden = random.Random(0), []
            for number in range(self.NEURONS):
                key = editor.m_add_node(0).m_get_data()
                if key is None:
                    raise RuntimeError("a neuron could not be added")
                editor.m_set_node(key, 0.0, 30.0 ** (number / max(1, self.NEURONS - 1)))
                hidden.append(key)
            for target in hidden:
                for source in (*range(-N.INPUT_COUNT, 0), *hidden):
                    self.s_Link(editor, source, target, dice)
            for link in [link for link in genome.connections if link[1] < N.OUTPUT_COUNT]:
                editor.m_remove(link)
            for target in range(N.OUTPUT_COUNT):
                editor.m_set_node(target, 0.0, 1.5)
                for source in hidden:
                    self.s_Link(editor, source, target, dice)
            return editor.m_get_genome()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Link(editor: GenomeEditor, source: int, target: int, dice: random.Random) -> bool:
        """Add one weak random link."""
        try:
            done = editor.m_add_link(source, target, dice.gauss(0.0, 0.15))
            if done.m_is_err():
                raise RuntimeError(done.m_get_message())
            return True
        except Exception:
            raise
        finally:
            pass
