"""The experiment on the graphics chip inside the processor, with its own start button."""

import pickle
from collections.abc import Callable
from pathlib import Path
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.answer_experiment import AnswerExperiment
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.answer_side import AnswerSide
from tools.vad_training.curve_pair import CurvePair
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.experiment_plan import ExperimentPlan
from tools.vad_training.field_sheet import FieldSheet
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import Network_From_Genome
from tools.vad_training.run_charts import RunCharts
from tools.vad_training.shown_schemes import ShownSchemes
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram


class ExperimentPage:
    """Left what it trains and the button, in the middle the best network of either population
    and their curves, right both beside each other and the jobs of the trait neurons.
    """

    NAMES: dict[str, str] = {AnswerSide.ANSWERS: "With trait neurons", AnswerSide.PLAIN: "Normal"}
    COLOURS: dict[str, str] = {AnswerSide.ANSWERS: T.SUCCESS, AnswerSide.PLAIN: T.CYAN}
    FIELDS: tuple[tuple[str, str], ...] = (
        ("sound", "Sound"), ("networks", "Networks in each group"),
        ("scenes", "Scenes in a generation"), ("minutes", "Minutes (0: until you stop it)"),
        ("jobs", "The three jobs count, % of the points"),
    )
    ROWS: tuple[tuple[str, str, str], ...] = (  # name, title, kind of number
        ("points", "Points", "points"), ("own", "Recognises its own sound", "share"),
        ("others", "Refuses other voices", "share"), ("noise", "Refuses noise", "share"),
        ("neurons", "Neurons", "count"), ("links", "Connections", "count"),
        ("price", "Price", "price"), ("generation", "Found in generation", "count"),
    )
    HINT: str = (
        "Two small groups of networks train beside each other on the graphics chip inside your "
        "processor, on the same sounds. In one group only three trait neurons may speak to the "
        "gate: \u201cown sound\u201d opens it, \u201crefuses voices\u201d and \u201crefuses "
        "noise\u201d shut it. They cost nothing. Goals, prices and the numbers of NEAT are those "
        "of stage 1. The normal trainings neither see it nor lose the large card to it.")
    JOBS: str = "How well the trait neurons do their jobs"
    GUESS: str = "50 % is guessing."
    START: str = "Start the experiment"
    STOP: str = "Stop the experiment"
    EMPTY: str = "The curves appear after the first generation"
    NOTHING: str = "No network yet"
    HIGH: int = 170

    def __init__(
        self, parent: Any, special: SpecialistRound, data_dir: Path, scale: float,
        on_message: Callable[[str], Any],
    ) -> None:
        """Build the page inside parent; data_dir has the scenes."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_special: SpecialistRound = special
            self.__m_data: Path = Path(data_dir)
            self.__m_settings: StudioSettings = StudioSettings(special.m_root)
            self.__m_on_message: Callable[[str], Any] = on_message
            self.__m_side: str = AnswerSide.ANSWERS
            self.__m_drawn: Any = None
            self.m_cells: dict[tuple[str, str], Any] = {}
            self.m_jobs: dict[str, tuple[Any, Any]] = {}
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(1, weight=1)
            self.m_frame.grid_rowconfigure(0, weight=1)
            left, middle, right = (self.__m_panel(place, wide) for place, wide in enumerate(
                (300, 0, 330)))
            self.__m_words(left, "Experiment: trait neurons", 15, 0)
            self.__m_words(left, self.HINT, 11, 1)
            self.m_sheet: FieldSheet = FieldSheet(left, self.m_type, 150)
            self.m_sheet.m_frame.grid(row=2, column=0, sticky="ew", padx=14, pady=(8, 8))
            self.m_go: Any = self.__m_ui.CTkButton(
                left, text=self.START, command=self.m_press, height=34, corner_radius=8,
                font=T.s_Font(13, True), fg_color=T.ACCENT, hover_color=T.ACCENT_LIGHT)
            self.m_go.grid(row=3, column=0, sticky="ew", padx=14)
            self.m_state: Any = self.__m_words(left, "", 12, 4)
            middle.grid_rowconfigure(1, weight=1)
            self.__m_switch: Any = RunCharts.s_Switch(
                self.__m_ui, middle, list(self.NAMES.values()), self.m_turn)
            self.__m_switch.set(self.NAMES[self.__m_side])
            self.__m_switch.grid(row=0, column=0, sticky="w", padx=14, pady=(10, 6))
            self.m_canvas: NetworkCanvas = NetworkCanvas(middle, scale)
            self.m_canvas.m_widget.grid(row=1, column=0, sticky="nsew", padx=2)
            self.m_curves: CurvePair = CurvePair(middle, scale, self.HIGH, self.EMPTY)
            self.m_curves.m_widget.grid(row=2, column=0, sticky="ew", padx=8, pady=(6, 10))
            self.__m_build_right(right)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ExperimentPage: {exc}") from exc
        finally:
            pass

    def __m_panel(self, place: int, wide: int) -> Any:
        """Return one of the three rounded panels."""
        try:
            panel = self.__m_ui.CTkFrame(
                self.m_frame, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER, width=wide or 200)
            panel.grid(row=0, column=place, sticky="nsew", padx=(10 * bool(place), 0))
            panel.grid_columnconfigure(0, weight=1)
            return panel
        except Exception:
            raise
        finally:
            pass

    def __m_words(self, parent: Any, text: str, size: int, row: int) -> Any:
        """Put a title or an explanation into a panel."""
        try:
            title = size > 12
            label = self.__m_ui.CTkLabel(
                parent, text=text, font=T.s_Font(size, title), anchor="w", justify="left",
                text_color=T.TEXT if title else T.MUTED, wraplength=0 if title else 272)
            label.grid(row=row, column=0, columnspan=3, sticky="ew", padx=14, pady=(10, 0))
            return label
        except Exception:
            raise
        finally:
            pass

    def __m_build_right(self, panel: Any) -> bool:
        """The table of both groups and the three jobs."""
        try:
            ui = self.__m_ui
            self.__m_words(panel, "The best network of each group", 13, 0)
            for place, side in enumerate(AnswerSide.SIDES, 1):
                ui.CTkLabel(panel, text=("Trait", "Normal")[place - 1], font=T.s_Font(11, True),
                            text_color=self.COLOURS[side], width=64, anchor="e").grid(
                                row=1, column=place, sticky="e", padx=(0, 14))
            for row, (name, title, _) in enumerate(self.ROWS, 2):
                ui.CTkLabel(panel, text=title, font=T.s_Font(12), text_color=T.TEXT, anchor="w",
                            height=24).grid(row=row, column=0, sticky="w", padx=(14, 4))
                for place, side in enumerate(AnswerSide.SIDES, 1):
                    cell = ui.CTkLabel(panel, text="\u2013", font=T.s_Font(12, True),
                                       text_color=T.TEXT, width=64, anchor="e", height=24)
                    cell.grid(row=row, column=place, sticky="e", padx=(0, 14))
                    self.m_cells[name, side] = cell
            after = len(self.ROWS) + 2
            self.__m_words(panel, self.JOBS, 13, after)
            self.__m_words(panel, self.GUESS, 11, after + 1)
            for step, role in enumerate(AnswerNeurons.ROLES):
                row, sign = after + 2 + 2 * step, "+" if AnswerNeurons.SIGNS[role] > 0 else "\u2212"
                ui.CTkLabel(panel, text=f"{sign} {AnswerNeurons.TITLES[role]}", font=T.s_Font(12),
                            text_color=T.TEXT, anchor="w", height=22).grid(
                                row=row, column=0, sticky="w", padx=(14, 4), pady=(6, 0))
                number = ui.CTkLabel(panel, text="\u2013", font=T.s_Font(12, True),
                                     text_color=T.TEXT, anchor="e", height=22)
                number.grid(row=row, column=2, sticky="e", padx=(0, 14), pady=(6, 0))
                bar = ui.CTkProgressBar(panel, height=6, fg_color=T.BORDER,
                                        progress_color=T.SUCCESS)
                bar.set(0.0)
                bar.grid(row=row + 1, column=0, columnspan=3, sticky="ew", padx=14)
                self.m_jobs[role] = number, bar
            return True
        except Exception:
            raise
        finally:
            pass

    def m_plan(self) -> ExperimentPlan:
        """Return what is set."""
        try:
            return ExperimentPlan.s_FromDict(self.__m_settings.m_get(StudioSettings.EXPERIMENT))
        except Exception:
            raise
        finally:
            pass

    def m_type(self, name: str, value: str) -> str:
        """Take a value; it counts for the next start. Returns why not, or an empty text."""
        try:
            made = self.m_plan().m_typed(name, value)
            self.__m_settings.m_set(StudioSettings.EXPERIMENT, made.m_to_dict())
            self.m_refresh()
            return ""
        except (ValueError, OSError) as exc:
            return str(exc)
        finally:
            pass

    def m_turn(self, title: str) -> bool:
        """Draw the best network of the other group."""
        try:
            self.__m_side = next(side for side, name in self.NAMES.items() if name == title)
            self.__m_switch.set(title)
            return self.m_refresh()
        except StopIteration:
            return False
        finally:
            pass

    def m_press(self) -> bool:
        """The button: start or stop."""
        try:
            root = self.__m_special.m_root
            folder = ExperimentPlan.s_Newest(root)
            if folder is not None and ExperimentPlan.s_IsActive(root):
                ExperimentPlan.s_Stop(folder)
                self.__m_on_message("The experiment ends after what it calculates now.")
                return True
            AnswerExperiment.s_Start(self.m_plan().m_begin(root), self.__m_data)
            self.__m_on_message("The experiment starts. Loading the sounds takes a moment.")
            return self.m_refresh()
        except (OSError, ValueError) as exc:
            self.__m_on_message(f"The experiment did not start: {exc}")
            return False
        finally:
            pass

    def m_refresh(self) -> bool:
        """Show the newest state."""
        try:
            plan, root = self.m_plan(), self.__m_special.m_root
            values, titles = plan.m_to_dict(), dict(zip(
                TrainingProgram.COLUMNS, TrainingProgram.TITLES, strict=True))
            self.m_sheet.m_show([(
                name, label, titles[values[name]] if name == "sound" else f"{values[name]:g}",
                tuple(titles[sound] for sound in ExperimentPlan.SOUNDS) if name == "sound" else (),
                ("", "")) for name, label in self.FIELDS])
            folder = ExperimentPlan.s_Newest(root)
            state, busy = ExperimentPlan.s_State(folder), ExperimentPlan.s_IsActive(root)
            self.m_go.configure(text=self.STOP if busy else self.START,
                                fg_color=T.RAISED if busy else T.ACCENT,
                                hover_color=T.BORDER if busy else T.ACCENT_LIGHT)
            self.m_state.configure(text=self.s_Words(state, titles))
            self.__m_fill(state.get("sides") or {})
            history = [] if folder is None else AnswerExperiment.s_History(folder)
            self.m_curves.m_show(
                [(self.NAMES[side], self.COLOURS[side],
                  [float(line.get(side, 0.0)) for line in history]) for side in AnswerSide.SIDES],
                ShownSchemes.c_Stage.m_most())
            return self.__m_draw(folder, state)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Words(state: dict[str, Any], titles: dict[str, str]) -> str:
        """Say in words how the experiment stands."""
        try:
            now = {"starting": "Loading the sounds", "running": "It trains",
                   "stopped": "Stopped", "finished": "Its time is over",
                   "failed": f"It failed: {state.get('problem', 'see its log')}"}.get(
                       str(state.get("state")), "Not started yet")
            lines = [now]
            if state.get("sound") in titles:
                lines[0] += f" \u00b7 {titles[state['sound']]}"
            if state.get("generation"):
                lines.append(f"Generation {state['generation']:,}, {state.get('pace', 0):.1f} s "
                             f"each, {state.get('seconds', 0.0) / 60.0:.0f} min")
            if state.get("chip"):
                lines.append(str(state["chip"]))
            return "\n".join(lines)
        except (KeyError, TypeError, ValueError):
            return ""
        finally:
            pass

    def __m_fill(self, sides: dict[str, dict[str, Any]]) -> bool:
        """Fill the table and the jobs."""
        try:
            most = ShownSchemes.c_Stage.m_most()
            for name, _, kind in self.ROWS:
                for side in AnswerSide.SIDES:
                    value = (sides.get(side) or {}).get(name)
                    self.m_cells[name, side].configure(text="\u2013" if value is None else {
                        "points": lambda one: f"{one * most:,.0f}",
                        "share": lambda one: f"{one:.1%}", "count": lambda one: f"{one:,}",
                        "price": lambda one: f"{one:,.1f}"}[kind](value))
            for role, (number, bar) in self.m_jobs.items():
                job = (sides.get(AnswerSide.ANSWERS) or {}).get(f"job_{role}")
                number.configure(text="\u2013" if job is None else f"{job:.1%}")
                bar.set(job or 0.0)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_draw(self, folder: Path | None, state: dict[str, Any]) -> bool:
        """Draw the best network of the chosen group; the trait neurons have their names."""
        try:
            facts = (state.get("sides") or {}).get(self.__m_side) or {}
            mark = str(folder), self.__m_side, facts.get("generation"), facts.get("worth")
            if mark == self.__m_drawn:
                return True
            self.__m_drawn = mark
            if folder is None or not facts:
                self.m_canvas.m_show(None, self.NOTHING)
                return True
            genome = pickle.loads(EvolutionRunFolder.s_Read(folder / f"{self.__m_side}.pkl"))
            view, names = Network_From_Genome(genome, tuple(state.get("times") or ())), dict(zip(
                getattr(genome, "answers", ()), AnswerNeurons.TITLES.values(), strict=False))
            for node in view["nodes"]:
                if node["id"] in names:
                    node["name"] = names[node["id"]]
            view["nodes"] = [node for node in view["nodes"]  # the other outputs are not in use
                             if not N.OPEN < node["id"] < N.OUTPUT_COUNT]
            self.m_canvas.m_show(view)
            return True
        except (OSError, pickle.UnpicklingError, EOFError):
            self.__m_drawn = None  # it is being replaced: the next look reads it
            return False
        finally:
            pass
