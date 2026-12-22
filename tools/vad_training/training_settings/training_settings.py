"""Every number a run is trained with, per method: limits, meaning, defaults and files."""

import json
from pathlib import Path
from typing import Any


class TrainingSettings:
    """The runs folder holds the settings for new runs; each run keeps its own copy."""

    FILE: str = "settings.json"
    # name, title, lowest, highest, standard, whole number
    TIME: tuple[Any, ...] = ("minutes", "Training time per run, minutes", 0.1, 10_000, 20, False)
    SEEDS: tuple[Any, ...] = (
        "seeds", "Start networks from the best model (0: none)", 0, 5000, 100, True,
    )
    SEED_STEP: tuple[Any, ...] = (
        "seed_step", "How much their variants differ, %", 0, 100, 10, False,
    )
    SPECS: dict[str, tuple[tuple[Any, ...], ...]] = {
        "neat": (
            ("generations", "Generations (0: until the time is up)", 0, 1_000_000, 0, True),
            ("minutes", "Training time per run, minutes", 0.1, 10_000, 60, False),
            ("population", "Candidate networks per generation", 60, 20_000, 1000, True),
            SEEDS,
            SEED_STEP,
            ("batches", "Batches per generation", 1, 20, 1, True),
            ("keep", "Generations per batch", 1, 100_000, 5, True),
            ("scenes", "Sound scenes per batch", 8, 2048, 128, True),
            ("survivors", "Best networks that breed, %", 1, 100, 10, False),
            ("elites", "Best kept unchanged per species", 0, 50, 5, True),
            ("weight_rate", "Chance that a weight changes, %", 0, 100, 20, False),
            ("weight_step", "Size of a weight change", 0.01, 5, 0.4, False),
            ("add_link", "Chance of a new link, %", 0, 100, 35, False),
            ("add_neuron", "Chance of a new neuron, %", 0, 100, 15, False),
            ("high_formant", "Chance to switch on F4 or F5, %", 0, 100, 10, False),
        ),
        "gru": (
            ("steps", "Training steps (0: until the time is up)", 0, 10_000_000, 0, True),
            TIME,
            SEEDS,
            SEED_STEP,
            ("scenes", "Sound scenes per batch", 8, 2048, 128, True),
            ("layers", "Layers of memory units", 1, 4, 2, True),
            ("units", "Memory units per layer", 1, 1024, 64, True),
            ("dropout", "Units switched off at random, %", 0, 90, 20, False),
            ("variation", "Random change of the sound colour", 0, 2, 0.1, False),
            ("learning_rate", "Learning rate at the start", 0.00001, 0.5, 0.003, False),
            ("check_every", "Steps between checks", 1, 10_000, 100, True),
            ("patience", "Stop after checks without progress (0: never)", 0, 100_000, 0, True),
        ),
        "hybrid": (
            ("steps", "Training steps (0: until the time is up)", 0, 10_000_000, 0, True),
            TIME,
            SEEDS,
            SEED_STEP,
            ("scenes", "Sound scenes per batch", 8, 2048, 128, True),
            ("layers_min", "Fewest hidden layers to try", 1, 12, 1, True),
            ("layers_max", "Most hidden layers to try", 1, 12, 8, True),
            ("layer_neurons", "Neurons in each added layer", 1, 64, 8, True),
            ("search_share", "Time to find the best number of layers, % (0: keep it)", 0, 90, 40,
             False),
            ("excerpt", "Seconds of a scene per step (shorter: faster)", 1, 10, 3, False),
            ("variation", "Random change of the sound colour", 0, 2, 0.1, False),
            ("learning_rate", "Learning rate at the start", 0.00001, 0.5, 0.005, False),
            ("check_every", "Steps between checks", 1, 10_000, 25, True),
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
    def s_Load(folder: Path, kind: str) -> "TrainingSettings":
        """Return the settings stored in a folder; standard values where nothing is stored."""
        try:
            settings = TrainingSettings(kind)
            path = Path(folder) / TrainingSettings.FILE
            if path.is_file():
                stored = json.loads(path.read_text(encoding="utf-8"))
                settings.m_change(stored.get(settings.m_kind, {}))
            return settings
        except (OSError, ValueError, AttributeError):
            return TrainingSettings(kind)
        finally:
            pass

    def m_save(self, folder: Path) -> bool:
        """Store the values; other methods in the same file are kept."""
        try:
            path = Path(folder) / self.FILE
            path.parent.mkdir(parents=True, exist_ok=True)
            stored: dict[str, Any] = {}
            if path.is_file():
                try:
                    stored = dict(json.loads(path.read_text(encoding="utf-8")))
                except ValueError:
                    stored = {}
            stored[self.m_kind] = self.__m_values
            path.write_text(json.dumps(stored, indent=1), encoding="utf-8")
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
            self.__m_values.update(checked)
            return True
        except ValueError:
            raise
        finally:
            pass
