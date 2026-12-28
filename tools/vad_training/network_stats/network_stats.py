"""The line below a network's name: its points, how often it is right, and its size."""

from pathlib import Path
from typing import Any

from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.candidate_log import CandidateLog
from tools.vad_training.chip_estimate import ChipEstimate
from tools.vad_training.evolution_run_store.utils import Run_Network_Size
from tools.vad_training.goal_points import GoalPoints
from tools.vad_training.measured_networks import MeasuredNetworks
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.neuron_price import NeuronPrice
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.quality_at_cost import QualityAtCost
from tools.vad_training.shown_schemes import ShownSchemes
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.torch_module_host import TorchModuleHost


class NetworkStats:
    """Always there, for every network that is drawn. What its training did not measure is
    measured now, on the same scenes and by the same rule. A share is green when its goal is
    reached.
    """

    WAITS: str = "measuring\u2026"
    NONE: str = "\u2013"
    NOT: str = "not measured"
    LOOK_MS: int = 150  # until the next look whether it is measured
    WHOLE: str = "Whole network"
    STAGE: str = "In its stage"
    QAC: str = "Quality at cost"  # points in the stage before any costs, by the price
    ORDER: tuple[str, ...] = (
        "right", "own", "speech", "whisper", "singing", "others", "kinds", "noise")
    SIZES: dict[str, str] = {"neurons": "Neurons", "links": "Connections", "price": "Price"}

    def __init__(self, parent: Any, data_dir: Path) -> None:
        """Build it empty; the owner places m_frame. data_dir has the scenes."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.m_measured: MeasuredNetworks = MeasuredNetworks(data_dir)
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.__m_lines: list[Any] = []
            for row in range(2):
                line = self.__m_ui.CTkFrame(self.m_frame, fg_color="transparent")
                line.grid(row=row, column=0, sticky="ew", pady=(0, 4))
                self.__m_lines.append(line)
            self.m_cells: dict[str, tuple[Any, Any]] = {}  # caption and value
            self.__m_names: tuple[str, ...] = ()
            self.m_jobs: Any = self.__m_ui.CTkLabel(  # only for networks with trait neurons
                self.m_frame, text="", font=T.s_Font(10), text_color=T.MUTED, height=16,
                anchor="w")
            self.__m_asked: tuple[Any, ...] | None = None
            self.__m_later: str = ""
            self.m_clear()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize NetworkStats: {exc}") from exc
        finally:
            pass

    def __m_build(self, names: tuple[str, ...]) -> bool:
        """Make the cells for a kind of network: points and size above, the shares below."""
        try:
            if names == self.__m_names:
                return False
            self.__m_names = names
            self.m_cells.clear()
            for line in self.__m_lines:
                for widget in line.winfo_children():
                    widget.destroy()
            above = {"whole": self.WHOLE, "stage": self.STAGE, **self.SIZES,
                     "chip": f"On {ChipEstimate.CHIP}"}
            below = {name: StepGoals.NAMES[name].capitalize() for name in names}
            below["qac"] = self.QAC
            for line, cells in zip(self.__m_lines, (above, below), strict=True):
                for place, (name, words) in enumerate(cells.items()):
                    line.grid_columnconfigure(place, weight=1, uniform="cell")
                    caption, value = (self.__m_ui.CTkLabel(
                        line, text=text, font=T.s_Font(size, bold), text_color=colour, height=16,
                        anchor="w") for text, size, bold, colour in (
                            (words, 10, False, T.MUTED), (self.NONE, 13, True, T.TEXT)))
                    caption.grid(row=0, column=place, sticky="ew")
                    value.grid(row=1, column=place, sticky="ew")
                    self.m_cells[name] = caption, value
                for place in range(len(cells), len(self.ORDER)):
                    line.grid_columnconfigure(place, weight=0, uniform="")
            return True
        except Exception:
            raise
        finally:
            pass

    def m_clear(self, column: str = "") -> bool:
        """No network is drawn."""
        try:
            return self.m_show(column, StepGoals(), {})
        except Exception:
            raise
        finally:
            pass

    def m_show(
        self, column: str, goals: StepGoals, values: dict[str, float | None],
        size: dict[str, Any] | None = None, words: str = NONE,
    ) -> bool:
        """Show values as StepGoals.s_Values makes them; words stands for all that is missing."""
        try:
            self.__m_asked = None
            return self.__m_write(column, goals, values, size, words)
        except Exception:
            raise
        finally:
            pass

    def m_measure(
        self, column: str, entry: dict[str, Any] | None, network: Any,
        size: dict[str, Any] | None = None,
    ) -> bool:
        """Show any network of a training, an entry of ModelHistory with its goals: a genome, or
        a GRU as CandidateLog reads it. None: it was not kept, size is all that is known;
        an empty size says that none is picked.

        Returns whether the numbers are there already.
        """
        try:
            if entry is None or size == {}:
                return self.m_clear(column)
            if isinstance(network, dict):
                size, kept = Run_Network_Size(network), network.get(CandidateLog.HOME)
                network = Path(kept) if kept else None
            elif network is not None:
                size = {**Population_Size(network), "chip": ChipEstimate.s_Whole(network)}
            if network is None:
                return not self.m_show(column, entry["goals"], {}, size, self.NOT)
            self.__m_asked = column, entry["goals"], Path(entry["folder"]), network, size
            return self.__m_look()
        except Exception:
            raise
        finally:
            pass

    def __m_look(self) -> bool:
        """Show the numbers once they are there, and look again until then."""
        try:
            if self.__m_later:
                self.m_frame.after_cancel(self.__m_later)
                self.__m_later = ""
            if self.__m_asked is None:
                return False
            column, goals, folder, network, size = self.__m_asked
            found = self.m_measured.m_get(folder, column, network)
            if found is None:
                self.__m_write(column, goals, {}, size, self.WAITS)
                self.__m_later = self.m_frame.after(self.LOOK_MS, self.__m_look)
                return False
            if MeasuredNetworks.PROBLEM in found:
                return not self.__m_write(column, goals, {}, size, self.NOT)
            values = StepGoals.s_Values(found["facts"], found["rating"], found["size"])
            return self.__m_write(column, goals, values, size)
        except Exception:
            raise
        finally:
            pass

    def __m_tell_jobs(self, values: dict[str, float | None]) -> bool:
        """Say how well the trait neurons do their jobs; nothing without them."""
        try:
            parts = [f"{AnswerNeurons.TITLES[role]} {values[key]:.0f} %"
                     for role in AnswerNeurons.ROLES
                     if values.get(key := f"job_{role}") is not None]
            if not parts:
                self.m_jobs.grid_remove()
                return False
            self.m_jobs.configure(text="Trait neurons (50 % is guessing):  "
                                  + "  \u00b7  ".join(parts))
            self.m_jobs.grid(row=len(self.__m_lines), column=0, sticky="ew")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_write(
        self, column: str, goals: StepGoals, values: dict[str, float | None],
        size: dict[str, Any] | None, words: str = NONE,
    ) -> bool:
        """Fill the cells."""
        try:
            names = {"right", *StepGoals.s_Names(column)}
            self.__m_build(tuple(name for name in self.ORDER if name in names))
            whole = StepGoals.s_Whole(values)
            points = goals.m_points(values) if whole is not None else None
            texts = {
                "whole": words if whole is None else GoalPoints.s_Words(
                    whole, ShownSchemes.c_Whole.m_most()),
                "stage": GoalPoints.s_Words(*points) if points else (
                    words if whole is None else self.NONE)}
            rule, price = ShownSchemes.c_Price or NeuronPrice(), values.get("price")
            if price is None:  # its training did not count it
                price = rule.m_price((size or {}).get("wiring"))
            for name in self.SIZES:
                count = price if name == "price" else (size or {}).get(name) or values.get(name)
                texts[name] = self.NONE if count is None else (
                    f"{count:,.1f}" if name == "price" else f"{count:,.0f}")
            plain = goals.m_points({**values, **dict.fromkeys(self.SIZES)})
            value = QualityAtCost.s_Value(
                plain[0] if plain and whole is not None else None, price)
            texts["qac"] = self.NONE if value is None else f"{value:,.1f}"
            texts["chip"] = ChipEstimate.s_Words(size) or self.NONE
            self.__m_tell_jobs(values)
            asked, missing = goals.m_asked(), goals.m_missing(values)
            for name in self.__m_names:
                value, wanted = values.get(name), asked.get(name)
                texts[name] = self.NONE if value is None else (
                    f"{value:.1f} of {wanted:g} %" if wanted else f"{value:.1f} %")
                self.m_cells[name][1].configure(
                    text_color=T.SUCCESS if wanted and name not in missing else T.TEXT)
            for name, text in texts.items():
                self.m_cells[name][1].configure(text=text)
            return True
        except Exception:
            raise
        finally:
            pass
