"""Every number a run is trained with, per method: limits, meaning, defaults and files."""

import json
import math
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder


class TrainingSettings:
    """The runs folder holds the settings for new runs, separately for NEAT 1, NEAT 2, GRU 1, ...

    Number 5 of every method is the control: it always starts with the standard values. Each run
    keeps its own copy of what it was started with.
    """

    FILE: str = "settings.json"
    CONTROL: str = " 5"
    # name, title, lowest, highest, standard, whole number
    TIME: tuple[Any, ...] = ("minutes", "Training time per run, minutes", 0.1, 10_000, 20, False)
    SEEDS: tuple[Any, ...] = (
        "seeds", "Start networks from the best model (0: none)", 0, 5000, 96, True,
    )
    SEED_STEP: tuple[Any, ...] = (
        "seed_step", "How much changed copies differ at the start, %", 0, 100, 12, False,
    )
    EXCERPT: tuple[Any, ...] = (
        "excerpt", "Seconds of a scene per step (shorter: faster)", 1, 10, 3, False,
    )
    STRONGEST: tuple[Any, ...] = (
        "strongest", "Strongest change for bad networks (1: off)", 1, 16, 4, False,
    )
    LIKES: tuple[tuple[Any, ...], ...] = (
        ("liked_share", "Children of networks you like or insert, %", 0, 50, 12, False),
        ("liked_keep", "Generations that a like counts", 1, 100_000, 48, True),
    )
    SPECS: dict[str, tuple[tuple[Any, ...], ...]] = {
        "neat": (
            ("generations", "Generations (0: until the time is up)", 0, 1_000_000, 0, True),
            ("minutes", "Training time per run, minutes (0: no limit)", 0, 10_000, 60, False),
            ("population", "Candidate networks per generation", 60, 20_000, 1024, True),
            SEED_STEP,
            ("batches", "Batches per generation", 1, 20, 1, True),
            ("keep", "Generations per batch", 1, 100_000, 6, True),
            ("scenes", "Sound scenes per batch", 8, 2048, 128, True),
            ("survivors", "Best networks that breed, %", 1, 100, 12, False),
            ("elites", "Best kept unchanged per species", 0, 50, 6, True),
            ("weight_rate", "Chance that a weight changes, %", 0, 100, 24, False),
            ("weight_step", "Size of a weight change", 0.01, 5, 0.375, False),
            ("add_link", "Chance of a new link, %", 0, 100, 32, False),
            ("add_neuron", "Chance of a new neuron, %", 0, 100, 16, False),
            STRONGEST,
            ("high_formant", "Chance to switch on F4 or F5, %", 0, 100, 12, False),
            *LIKES,
            ("random_share", "Best plus random neurons, first 20 generations, %", 0, 50, 6, False),
        ),
        "gru": (
            ("steps", "Training steps (0: until the time is up)", 0, 10_000_000, 0, True),
            ("minutes", "Training time per run, minutes (0: no limit)", 0, 10_000, 60, False),
            SEEDS,
            SEED_STEP,
            ("scenes", "Sound scenes per batch", 8, 2048, 128, True),
            ("layers", "Layers of memory units", 1, 4, 2, True),
            ("units", "Memory units per layer", 1, 1024, 64, True),
            ("dropout", "Units switched off at random, %", 0, 90, 24, False),
            ("variation", "Random change of the sound colour", 0, 2, 0.09375, False),
            ("learning_rate", "Learning rate at the start", 0.00001, 0.5, 0.0029296875, False),
            ("check_every", "Steps between checks", 1, 10_000, 96, True),
            ("patience", "Stop after checks without progress (0: never)", 0, 100_000, 0, True),
            ("setback", "Setback: error worse than the best by, %", 1, 1000, 24, False),
            ("setback_checks", "Goes back when that lasts for more checks", 0, 1000, 6, True),
        ),
        "hybrid": (
            ("generations", "Generations (0: until the time is up)", 0, 1_000_000, 0, True),
            ("minutes", "Training time per run, minutes", 0.1, 10_000, 60, False),
            ("population", "Networks per generation", 4, 2000, 96, True),
            ("group", "Networks trained at once (more: faster, needs memory)", 1, 500, 48, True),
            ("train_seconds", "Training per network and generation, seconds", 0.1, 3600, 30, False),
            ("final_share", "Time for the final training of the winner, %", 0, 90, 25, False),
            ("survivors", "Best networks that breed, %", 1, 100, 24, False),
            ("elites", "Best kept unchanged", 0, 100, 6, True),
            ("crossover", "Children with two parents, %", 0, 100, 32, False),
            ("simpler", "Children that get simpler, %", 0, 100, 64, False),
            ("larger", "Children that grow, %", 0, 100, 16, False),
            ("cut_most", "Most links cut from a simpler child, %", 1, 90, 48, False),
            ("remove_neuron", "Simpler: chance to lose neurons too, %", 0, 100, 32, False),
            ("add_neuron", "Growing: chance of new neurons (else links), %", 0, 100, 48, False),
            ("change_layers", "Simpler or growing: chance of a layer, %", 0, 100, 16, False),
            ("prune_loss", "Rating points the final cutting may cost", 0, 50, 2, False),
            ("layers_min", "Fewest hidden layers", 1, 20, 1, True),
            ("layers_max", "Most hidden layers", 1, 20, 8, True),
            ("layer_neurons", "Neurons in each added layer", 1, 64, 8, True),
            ("seed_step", "Random change of the values of a child, %", 0, 100, 3, False),
            STRONGEST,
            *LIKES,
            ("imitation", "Learning from the best GRU (0: not at all)", 0, 100, 4, False),
            ("scenes", "Sound scenes per batch", 8, 2048, 64, True),
            ("excerpt", "Seconds of a scene per step (shorter: faster)", 1, 10, 2, False),
            ("variation", "Random change of the sound colour", 0, 2, 0.09375, False),
            ("learning_rate", "Learning rate at the start", 0.00001, 0.5, 0.005859375, False),
        ),
        "translation": (  # a GRU into a NEAT-style network; not shown in the window
            ("steps", "Training steps (0: until the time is up)", 0, 10_000_000, 0, True),
            TIME,
            ("scenes", "Sound scenes per batch", 8, 2048, 128, True),
            EXCERPT,
            ("variation", "Random change of the sound colour", 0, 2, 0.09375, False),
            ("learning_rate", "Learning rate at the start", 0.00001, 0.5, 0.005859375, False),
            ("check_every", "Steps between checks", 1, 10_000, 24, True),
            ("patience", "Stop after checks without progress (0: never)", 0, 100_000, 0, True),
        ),
    }

    def __init__(self, kind: str) -> None:
        """Start with a method's standard values."""
        try:
            self.m_kind: str = kind if kind in self.SPECS else "neat"
            self.__m_values: dict[str, float] = {
                spec[0]: float(spec[4]) for spec in self.SPECS[self.m_kind]
            }
        except Exception as exc:
            raise RuntimeError("Failed to initialize TrainingSettings") from exc
        finally:
            pass

    @staticmethod
    def s_IsControl(name: str) -> bool:
        """True for the run of a method whose settings cannot be changed."""
        try:
            return name.endswith(TrainingSettings.CONTROL)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Load(folder: Path, kind: str, name: str = "") -> "TrainingSettings":
        """Return stored settings; standard values where nothing is stored.

        With a name (NEAT 1) those for new runs of exactly that name, else a run's own copy.
        """
        try:
            settings = TrainingSettings(kind)
            path = Path(folder) / TrainingSettings.FILE
            if path.is_file() and not TrainingSettings.s_IsControl(name):
                stored = json.loads(path.read_text(encoding="utf-8"))
                shared = stored.get(settings.m_kind, {})  # from before settings had names
                settings.m_change(stored.get(name, shared))
            return settings
        except (OSError, ValueError, AttributeError):
            return TrainingSettings(kind)
        finally:
            pass

    def m_save(self, folder: Path, name: str = "") -> bool:
        """Store the values, for one name or as a run's own copy; the rest of the file is kept."""
        try:
            if self.s_IsControl(name):
                return False
            path = Path(folder) / self.FILE
            path.parent.mkdir(parents=True, exist_ok=True)
            stored: dict[str, Any] = {}
            if path.is_file():
                try:
                    stored = dict(json.loads(path.read_text(encoding="utf-8")))
                except ValueError:
                    stored = {}
            stored[name or self.m_kind] = self.__m_values
            EvolutionRunFolder.s_Write(path, json.dumps(stored, indent=1).encode("utf-8"))
            return True
        except OSError:
            return False
        finally:
            pass

    def m_get(self, name: str) -> float:
        """Return one value."""
        try:
            return self.__m_values[name]
        except KeyError as exc:
            raise ValueError(f"{self.m_kind} has no setting '{name}'") from exc
        finally:
            pass

    def m_seconds(self) -> float:
        """Return the training time in seconds; infinite when only steps or generations count."""
        try:
            return 60.0 * self.__m_values["minutes"] or math.inf
        except KeyError as exc:
            raise ValueError(f"{self.m_kind} has no training time") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, float]:
        """Return every value by name."""
        try:
            return dict(self.__m_values)
        except Exception:
            return {}
        finally:
            pass

    def m_change(self, values: dict[str, Any]) -> bool:
        """Take over values; raises ValueError naming the first one that is not possible."""
        try:
            checked = {}
            for name, title, low, high, _, whole in self.SPECS[self.m_kind]:
                if name not in values:
                    continue
                try:
                    number = float(values[name])
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"{title}: '{values[name]}' is not a number") from exc
                if not low <= number <= high or (whole and number != int(number)):
                    kind = "a whole number" if whole else "a number"
                    raise ValueError(f"{title}: must be {kind} from {low:g} to {high:g}")
                checked[name] = number
            whole_set = {**self.__m_values, **checked}
            if whole_set.get("layers_min", 0) > whole_set.get("layers_max", 0):
                raise ValueError("Fewest hidden layers: must not be more than the most")
            if whole_set.get("simpler", 0) + whole_set.get("larger", 0) > 100:
                raise ValueError("Children that get simpler or grow: together at most 100 %")
            ends = whole_set.get("steps", whole_set.get("generations", 0))
            if not whole_set["minutes"] and not ends:
                raise ValueError("No time limit: set a number of steps or generations then")
            self.__m_values.update(checked)
            return True
        except ValueError:
            raise
        finally:
            pass
