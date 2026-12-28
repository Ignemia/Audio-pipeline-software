"""Every number a run is trained with, per method: limits, meaning, defaults and files."""

import json
import math
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder


class TrainingSettings:
    """The runs folder holds the settings for new runs, separately for NEAT 1, NEAT 2, GRU 1, ...

    Number 5 of every method is the control: it always starts with the standard values. Each run
    keeps its own copy of what it was started with. Some GRU runs have standard values of their
    own, so that every one starts with a network of another size. The time of a run is a maximum:
    within a round it gets its share of the round's time (RoundClock), which is often less.
    """

    FILE: str = "settings.json"
    CONTROL: str = " 5"
    # name, title, lowest, highest, standard, whole number
    SEEDS: tuple[Any, ...] = (
        "seeds", "Start networks from the best model (0: none)", 0, 5000, 96, True,
    )
    SEED_STEP: tuple[Any, ...] = (
        "seed_step", "How much changed copies differ at the start, %", 0, 100, 12, False,
    )
    RUNNERS: dict[str, dict[str, float]] = {
        "GRU 1": {"layers": 1, "units": 192},
        "GRU 2": {"layers": 2, "units": 192, "networks": 1},
        "GRU 3": {"layers": 3, "units": 192, "networks": 1},
        "GRU 4": {"layers": 3, "units": 12, "units_2": 8, "units_3": 10, "dropout": 0},
        "GRU 6": {"layers": 2, "units": 5, "units_2": 3, "dropout": 0},
    }
    STRONGEST: tuple[Any, ...] = (
        "strongest", "Strongest change for bad networks (1: off)", 1, 16, 4, False,
    )
    QAC: tuple[tuple[Any, ...], ...] = (  # see QualityAtCost
        ("qac_last", "Last generation that breeds by it (0: never)", 0, 1_000, 8, True),
        ("qac_quality", "Exponent of the quality, at the start", 0, 5, 1.2, False),
        ("qac_cost", "Exponent of the cost, at the start", 0, 5, 0.8, False),
        ("qac_quality_end", "Exponent of the quality, at the end", 0, 5, 1.0, False),
        ("qac_cost_end", "Exponent of the cost, at the end", 0, 5, 1.4, False),
    )
    TRAIT_JOBS: tuple[Any, ...] = (  # see AnswerWiring
        "trait_jobs", "Trait neurons: their jobs count, % of the points (0: none)",
        0, 100, 48, False)
    TRAITS: tuple[tuple[Any, ...], ...] = (  # see TraitPool and AnswerWiring
        TRAIT_JOBS,
        ("trait_chance", "Dominant traits that are passed on, % (0: no traits)", 0, 100, 96, False),
        ("trait_most", "Traits known at once", 1, 200, 24, True),
        ("trait_give_up", "Generations in a row without an advantage until a trait goes",
         1, 1000, 12, True),
        ("trait_start", "Networks of a new round that get each known trait, %", 0, 100, 24,
         False),
        ("trait_links", "Connections of a trait, at most", 2, 12, 6, True),
        ("trait_neurons", "Neurons of a trait, at most", 1, 5, 3, True),
        ("trait_sure", "How clear a trait must be, in spreads", 1, 100, 4, False),
    )
    ADVANTAGE: tuple[Any, ...] = (
        "advantage", "One spread better breeds so many times as often", 1, 100, 4, False)
    LIKES: tuple[tuple[Any, ...], ...] = (
        ("liked_share", "Children of networks you like or insert, %", 0, 50, 12, False),
        ("liked_keep", "Generations that a like counts, in every round", 1, 100_000, 48, True),
    )
    GROWTH: tuple[tuple[Any, ...], ...] = (  # large networks while the rating stands still
        ("grow_neurons", "Grow: more neurons with every wave", 1, 160, 16, True),
        ("grow_waves", "Grow: waves before they start small again", 1, 32, 8, True),
        ("grow_share", "Grow: large new networks, % of the population", 1, 90, 24, False),
        ("grow_parents", "Grow: best large networks that breed", 1, 100, 4, True),
        ("grow_children", "Grow: children of each with the front runner", 1, 32, 3, True),
    )
    GROW_AFTER: str = "Grow after generations without a better rating (0: never)"
    NEW_AT_ONCE: tuple[Any, ...] = ("new_at_once", "New neurons at once, 1 up to", 1, 64, 15, True)
    NEW_LINKS: tuple[Any, ...] = (
        "new_links", "Connections of a new neuron, % of all possible", 5, 100, 48, False,
    )
    SPECS: dict[str, tuple[tuple[Any, ...], ...]] = {
        "neat": (
            ("generations", "Generations (0: until the time is up)", 0, 1_000_000, 0, True),
            ("minutes", "Longest training per run, minutes (0: no limit)", 0, 10_000, 15, False),
            ("population", "Candidate networks per generation", 60, 20_000, 512, True),
            SEED_STEP,
            ("batches", "Batches per generation", 1, 20, 1, True),
            ("keep", "Generations per batch", 1, 100_000, 6, True),
            ("scenes", "Sound scenes per batch", 8, 2048, 128, True),
            ADVANTAGE,
            ("elites", "Best kept unchanged per species", 0, 50, 6, True),
            ("weight_rate", "Chance that a weight changes, %", 0, 100, 24, False),
            ("weight_step", "Size of a weight change", 0.01, 5, 0.375, False),
            ("add_link", "Chance of a new connection, %", 0, 100, 32, False),
            ("add_neuron", "Chance of a new neuron, %", 0, 100, 16, False),
            ("remove_link", "Chance to lose a connection, %", 0, 100, 4, False),
            ("remove_neuron", "Chance to lose a neuron, %", 0, 100, 2, False),
            ("grow_after", GROW_AFTER, 0, 1000, 3, True),
            NEW_AT_ONCE,
            NEW_LINKS,
            *GROWTH,
            ("grow_strength", "Grow: strength of the new connections out", 0, 1, 0.09375, False),
            ("gate_links", "Connections to the gates, %", 0, 100, 12, False),
            STRONGEST,
            ("high_formant", "Chance to switch on F4 or F5, %", 0, 100, 12, False),
            *LIKES,
            *QAC,
            *TRAITS,
            ("random_share", "Best plus random neurons, first 20 generations, %", 0, 50, 6, False),
        ),
        "gru": (
            ("generations", "Generations, recombined after each", 1, 1000, 5, True),
            ("steps", "Training steps per generation", 1, 1_000_000, 1000, True),
            ("minutes", "Longest training per run, minutes (0: no limit)", 0, 10_000, 0, False),
            SEEDS,
            ("networks", "Add the best NEAT and HYBRID network (1: yes)", 0, 1, 0, True),
            SEED_STEP,
            ("scenes", "Sound scenes per batch", 8, 2048, 128, True),
            ("layers", "Layers of memory units", 1, 4, 2, True),
            ("units", "Memory units per layer", 1, 1024, 64, True),
            ("units_2", "Memory units in layer 2 (0: as the one before)", 0, 1024, 0, True),
            ("units_3", "Memory units in layer 3 (0: as the one before)", 0, 1024, 0, True),
            ("dropout", "Units switched off at random, %", 0, 90, 24, False),
            TRAIT_JOBS,
            ("variation", "Random change of the sound colour", 0, 2, 0.09375, False),
            ("learning_rate", "Learning rate at the start", 0.00001, 0.5, 0.0029296875, False),
            ("check_every", "Steps between checks", 1, 10_000, 96, True),
            ("patience", "Stop after checks without progress (0: never)", 0, 100_000, 0, True),
            ("setback", "Setback: error worse than the best by, %", 1, 1000, 24, False),
            ("setback_checks", "Goes back when that lasts for more checks", 0, 1000, 6, True),
            ("grow_after", "Grow after generations without a lower error (0: never)",
             0, 1000, 1, True),
            ("grow_gain", "Grow: an error counts as lower from, %", 0, 100, 0.5, False),
            ("grow_units", "Grow: more new units with every wave", 1, 512, 32, True),
            ("grow_waves", "Grow: waves before they start small again", 1, 32, 3, True),
            ("grow_most", "Grow: most units per layer", 8, 1024, 384, True),
            ("grow_shake", "Grow: strongest change of the old values, %", 0, 100, 24, False),
        ),
        "hybrid": (
            ("generations", "Generations (0: until the time is up)", 0, 1_000_000, 0, True),
            ("minutes", "Longest training per run, minutes", 0.1, 10_000, 15, False),
            ("population", "Networks per generation", 4, 2000, 48, True),
            ("group", "Networks trained at once (more: faster, needs memory)", 1, 500, 48, True),
            ("step_memory", "Card memory for one training step of those, MB (less: slower)",
             256, 24_576, 1024, True),
            ("train_seconds", "Training per network and generation, seconds", 0.1, 3600, 12, False),
            ("final_share", "Time for the final training of the winner, %", 0, 90, 25, False),
            ADVANTAGE,
            ("elites", "Best kept unchanged", 0, 100, 6, True),
            ("crossover", "Children with two parents, %", 0, 100, 32, False),
            ("simpler", "Children that get simpler, %", 0, 100, 64, False),
            ("larger", "Children that grow, %", 0, 100, 16, False),
            ("lose_link", "Any child: chance to lose connections, %", 0, 100, 0, False),
            ("lose_neuron", "Any child: chance to lose neurons, %", 0, 100, 0, False),
            ("cut_most", "Most connections cut from a simpler child, %", 1, 90, 48, False),
            ("remove_neuron", "Simpler: chance to lose neurons too, %", 0, 100, 32, False),
            ("add_neuron", "Growing: chance of new neurons, %", 0, 100, 48, False),
            NEW_LINKS,
            ("grow_after", GROW_AFTER, 0, 1000, 2, True),
            *GROWTH,
            ("grow_strength", "Grow: strength of the new connections out", 0, 1, 0.01171875, False),
            ("stall_after", "Stuck after generations without a new best (0: never)",
             0, 1000, 5, True),
            ("stall_add_neuron", "Stuck: chance of a new neuron, %", 0, 100, 32, False),
            ("stall_remove_neuron", "Stuck: chance to lose a neuron, %", 0, 100, 12, False),
            ("rise_add", "Stuck: new neuron chance rises per generation", 0, 100, 5, False),
            ("rise_remove", "Stuck: losing chance rises per generation", 0, 100, 2, False),
            ("rise_most", "Stuck: chances rise to at most this many times", 1, 10, 2, False),
            NEW_AT_ONCE,
            ("gate_links", "Connections to the gates, %", 0, 100, 12, False),
            ("change_layers", "Simpler or growing: chance of a layer, %", 0, 100, 16, False),
            ("prune_loss", "Rating points the final cutting may cost", 0, 50, 2, False),
            ("layers_min", "Fewest hidden layers", 1, 20, 1, True),
            ("layers_max", "Most hidden layers", 1, 20, 8, True),
            ("layer_neurons", "Neurons in each added layer", 1, 64, 8, True),
            ("seed_step", "Random change of the values of a child, %", 0, 100, 3, False),
            STRONGEST,
            *LIKES,
            ("imitation", "Learning from the best GRU (0: not at all)", 0, 100, 4, False),
            TRAIT_JOBS,
            ("scenes", "Sound scenes per batch", 8, 2048, 64, True),
            ("excerpt", "Seconds of a scene per step (shorter: faster)", 1, 10, 2, False),
            ("variation", "Random change of the sound colour", 0, 2, 0.09375, False),
            ("learning_rate", "Learning rate at the start", 0.00001, 0.5, 0.005859375, False),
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
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    @staticmethod
    def s_Load(folder: Path, kind: str, name: str = "") -> "TrainingSettings":
        """Return stored settings; standard values where nothing is stored.

        With a name (NEAT 1) those for new runs of exactly that name, else a run's own copy.
        A runner with standards of its own (RUNNERS) has those where nothing is stored for it.
        """
        try:
            settings = TrainingSettings(kind)
            own = TrainingSettings.RUNNERS.get(name, {}) if settings.m_kind == "gru" else {}
            settings.m_change(own)
            path = Path(folder) / TrainingSettings.FILE
            if path.is_file() and not TrainingSettings.s_IsControl(name):
                stored = json.loads(path.read_text(encoding="utf-8"))
                # from before settings had names; a runner with its own standards skips it
                shared = {} if own else stored.get(settings.m_kind, {})
                values = dict(stored.get(name, shared))
                if settings.m_kind == "gru":
                    values = TrainingSettings.c_Current(values, name)
                settings.m_change(values)
            return settings
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            return AppLog.s_Expected(exc, TrainingSettings(kind))
        finally:
            pass

    @staticmethod
    def c_Current(values: dict[str, Any], name: str) -> dict[str, Any]:
        """Return stored GRU values without those that no longer fit training in generations.

        Values saved before there were generations counted the steps and the time of a whole run.
        For new runs of a name, the sizes saved then give way to the runner's standards too.
        """
        try:
            if "generations" in values:
                return values
            outdated: set[str] = set()
            if name:
                outdated = {"steps", "minutes", *TrainingSettings.RUNNERS.get(name, {})}
            elif float(values.get("steps", 1)) < 1:
                outdated = {"steps"}  # 0 meant "until the time is up"
            return {key: value for key, value in values.items() if key not in outdated}
        except (TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, values)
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
                except ValueError as exc:
                    AppLog.s_Expected(exc, None)
                    stored = {}
            stored[name or self.m_kind] = self.__m_values
            AppLog.s_Debug("settings stored", file=str(path), name=name or self.m_kind)
            EvolutionRunFolder.s_Write(path, json.dumps(stored, indent=1).encode("utf-8"))
            return True
        except OSError as exc:
            return AppLog.s_Handled(exc, False)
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

    def m_widths(self) -> tuple[int, ...]:
        """Return the memory units of every layer of a GRU, first layer first."""
        try:
            widths = [int(self.__m_values["units"])]
            own = [int(self.__m_values["units_2"]), int(self.__m_values["units_3"])]
            for layer in range(1, int(self.__m_values["layers"])):
                units = own[layer - 1] if layer <= len(own) else 0
                widths.append(units or widths[-1])
            return tuple(widths)
        except KeyError as exc:
            raise ValueError(f"{self.m_kind} has no memory layers") from exc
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
        except Exception as exc:
            return AppLog.s_Handled(exc, {})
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
