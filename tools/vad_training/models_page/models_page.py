"""The models viewer: progress, history, front runner and every single network."""

from pathlib import Path
from typing import Any

from tools.vad_training.candidate_log import CandidateLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.generation_table import GenerationTable
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.model_card import ModelCard
from tools.vad_training.model_history import ModelHistory
from tools.vad_training.models_page.utils import (
    Models_Card,
    Models_Curve,
    Models_Facts,
    Models_Leader,
    Models_Line,
    Models_Newest,
    Models_Switch,
    Models_Waiting,
)
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import Network_From_Genome, Network_From_Model
from tools.vad_training.pick_list import PickList
from tools.vad_training.population_view import PopulationView
from tools.vad_training.progress_chart import ProgressChart
from tools.vad_training.score_chart import ScoreChart
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram


class ModelsPage:
    """Above the six networks; left all trainings of the picked one; in the middle a network with
    a chart to pick others from; right what is known about it and the winner of every generation.

    Without a choice the newest training is followed. The switch above the drawing says whose best
    network is drawn: the whole training's, or that of its newest generation, complete or not.
    """

    PROGRESS: str = "Progress"
    WINNERS: str = "Generations"
    POPULATION: str = "Population"
    NEWEST: str = "newest"
    FRONT: str = "front"
    NOTHING: str = "No network yet"
    RUNNER: str = "Best of runner"
    GENERATION: str = "Best of generation"

    def __init__(
        self, parent: Any, store: EvolutionRunStore, special: SpecialistRound, scale: float
    ) -> None:
        """Build the page inside parent."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_store: EvolutionRunStore = store
            self.__m_special: SpecialistRound = special
            self.__m_history: ModelHistory = ModelHistory(special, store)
            self.__m_column: str = TrainingProgram.COLUMNS[0]
            self.__m_picked: str = self.NEWEST
            self.__m_generation: int = -1
            self.__m_whose: str = self.RUNNER
            self.__m_entry: dict[str, Any] | None = None
            self.__m_records: list[dict[str, Any]] = []
            self.__m_steps: list[dict[str, Any]] = []
            self.__m_candidates: list[dict[str, Any]] = []
            self.__m_drawn: Any = None
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(1, weight=1)
            self.m_frame.grid_rowconfigure(1, weight=1)
            self.__m_build_cards()
            left = self.__m_panel(0, (0, 10), 290)
            self.__m_trainings: PickList = PickList(
                left, (("Training", 126), ("Method", 58), ("Result", 58)), self.m_pick
            )
            self.__m_trainings.m_frame.grid(row=0, column=0, sticky="nsew", padx=(10, 4), pady=10)
            left.grid_rowconfigure(0, weight=1)
            self.__m_build_middle(scale)
            right = self.__m_panel(2, (10, 0), 300)
            right.grid_rowconfigure(1, weight=1)
            self.__m_facts: Any = self.__m_ui.CTkLabel(
                right, text="", font=T.s_Font(12), text_color=T.TEXT, justify="left", anchor="nw",
                wraplength=270,
            )
            self.__m_facts.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 8))
            self.__m_table: GenerationTable = GenerationTable(right, self.m_generation)
            self.__m_table.m_frame.grid(row=1, column=0, sticky="nsew", padx=(12, 4), pady=(0, 10))
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ModelsPage: {exc}") from exc
        finally:
            pass

    def __m_panel(self, column: int, pad: tuple[int, int], width: int = 0) -> Any:
        """Return a rounded panel in the lower part."""
        try:
            panel = self.__m_ui.CTkFrame(
                self.m_frame, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER, width=width or 200,
            )
            panel.grid(row=1, column=column, sticky="nsew", padx=pad)
            panel.grid_columnconfigure(0, weight=1)
            if width:
                panel.grid_propagate(False)
            return panel
        except Exception:
            raise
        finally:
            pass

    def __m_build_cards(self) -> bool:
        """The six networks."""
        try:
            line = self.__m_ui.CTkFrame(self.m_frame, fg_color="transparent")
            line.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 10))
            self.__m_cards: dict[str, ModelCard] = {}
            titles = zip(TrainingProgram.COLUMNS, TrainingProgram.TITLES, strict=True)
            for place, (column, title) in enumerate(titles):
                line.grid_columnconfigure(place, weight=1, uniform="card")
                card = ModelCard(line, title, lambda column=column: self.m_open(column))
                card.m_frame.grid(row=0, column=place, sticky="ew", padx=(0 if not place else 6, 0))
                self.__m_cards[column] = card
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build_middle(self, scale: float) -> bool:
        """The network above, the three charts in one place below."""
        try:
            panel = self.__m_panel(1, (0, 0))
            panel.grid_rowconfigure(1, weight=1)
            head = self.__m_ui.CTkFrame(panel, fg_color="transparent")
            head.grid(row=0, column=0, sticky="ew", padx=(16, 14), pady=(10, 6))
            head.grid_columnconfigure(0, weight=1)
            self.__m_title: Any = self.__m_ui.CTkLabel(
                head, text="", font=T.s_Font(15, True), text_color=T.TEXT, anchor="w"
            )
            self.__m_title.grid(row=0, column=0, sticky="ew")
            self.__m_switch: Any = Models_Switch(
                self.__m_ui, head, [self.RUNNER, self.GENERATION], self.m_whose
            )
            self.__m_switch.grid(row=0, column=1, sticky="e", padx=(10, 0))
            self.__m_network: NetworkCanvas = NetworkCanvas(panel, scale)
            self.__m_network.m_widget.grid(row=1, column=0, sticky="nsew", padx=2)
            self.__m_view: Any = Models_Switch(
                self.__m_ui, panel, [self.PROGRESS, self.WINNERS, self.POPULATION], self.m_turn
            )
            self.__m_view.grid(row=2, column=0, sticky="w", padx=14, pady=(8, 2))
            self.__m_progress: ProgressChart = ProgressChart(panel, scale)
            self.__m_progress.m_on_pick = self.__m_pick_step
            self.__m_scores: ScoreChart = ScoreChart(panel, scale)
            self.__m_scores.m_on_pick = self.m_generation
            self.__m_crowd: PopulationView = PopulationView(panel, scale, self.__m_met)
            self.__m_grus: PickList = PickList(
                panel, (("Every GRU of this training", 200), ("Error", 70), ("Came from", 160)),
                self.__m_pick_gru,
            )
            self.__m_grus.m_table.configure(height=7)
            self.__m_views: dict[str, Any] = {
                self.PROGRESS: self.__m_progress.m_widget, self.WINNERS: self.__m_scores.m_widget,
                self.POPULATION: self.__m_crowd.m_frame,
            }
            self.__m_view.set(self.PROGRESS)
            self.__m_place()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_whose(self, name: str) -> bool:
        """Draw the best network of the training or of its newest generation from now on."""
        try:
            self.__m_whose, self.__m_generation, self.__m_drawn = name, -1, None
            if self.__m_view.get() == self.POPULATION:
                self.__m_view.set(self.PROGRESS)
            return self.m_refresh()
        except Exception:
            return False
        finally:
            pass

    def __m_place(self) -> bool:
        """Show the chart that is picked."""
        try:
            name, gru = self.__m_view.get(), self.__m_is_gru()
            picked = self.__m_generation >= 0 or name == self.POPULATION
            whose = "" if picked else self.__m_whose  # another network is drawn: neither is on
            if self.__m_switch.get() != whose:
                self.__m_switch.set(whose)
            widgets = {**self.__m_views, "": self.__m_grus.m_frame}
            wanted = "" if name == self.POPULATION and gru else name
            for key, widget in widgets.items():
                if key == wanted:
                    widget.grid(row=3, column=0, sticky="ew", padx=8, pady=(2, 10))
                else:
                    widget.grid_remove()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_is_gru(self) -> bool:
        """True when the shown training made GRUs, which have no evolved population."""
        try:
            return self.__m_entry is not None and self.__m_entry["method"] == T.METHODS["gru"][0]
        except Exception:
            return False
        finally:
            pass

    def m_open(self, column: str, key: str = "") -> bool:
        """Show another of the six networks, and one of its trainings or the newest."""
        try:
            self.__m_column, self.__m_picked = column, key or self.NEWEST
            self.__m_generation, self.__m_drawn = -1, None
            return self.m_refresh()
        except Exception:
            return False
        finally:
            pass

    def m_pick(self, key: str) -> bool:
        """Show a training."""
        try:
            self.__m_picked, self.__m_generation, self.__m_drawn = key, -1, None
            return self.m_refresh()
        except Exception:
            return False
        finally:
            pass

    def __m_pick_step(self, place: int) -> bool:
        """A round was clicked in the curve over all rounds."""
        try:
            return self.m_pick(self.__m_steps[place]["key"])
        except (IndexError, KeyError):
            return False
        finally:
            pass

    def m_turn(self, name: str) -> bool:
        """Show another chart; the network drawn follows it."""
        try:
            self.__m_view.set(name)
            self.__m_drawn = None
            if name == self.POPULATION:
                self.__m_generation = -1
            return self.m_refresh()
        except Exception:
            return False
        finally:
            pass

    def m_generation(self, index: int) -> bool:
        """Show the winner of a generation of the shown training."""
        try:
            if self.__m_entry is None or index == self.__m_generation:
                return False
            if self.__m_picked == self.NEWEST:  # stay here when the next training begins
                self.__m_picked = self.__m_entry["key"]
            self.__m_generation, self.__m_drawn = index, None
            if self.__m_view.get() == self.POPULATION:
                self.__m_view.set(self.WINNERS)
            self.__m_table.m_select(index)
            return self.m_refresh()
        except Exception:
            return False
        finally:
            pass

    def __m_choose(self, entries: list[dict[str, Any]]) -> dict[str, Any] | None:
        """Return the training to show."""
        try:
            front = self.__m_history.m_front(self.__m_column)
            if self.__m_picked == self.FRONT and front is not None:
                return front
            for entry in entries:
                if entry["key"] == self.__m_picked:
                    return entry
            self.__m_picked = self.NEWEST
            return entries[0] if entries else front
        except Exception:
            raise
        finally:
            pass

    def m_refresh(self) -> bool:
        """Show the newest state."""
        try:
            rows = self.__m_special.m_rows()
            now = max(self.__m_history.m_programs(), default=0)
            for column, card in self.__m_cards.items():
                made = [one for one in self.__m_history.m_entries(column) if one["program"] == now]
                card.m_show(*Models_Card(column, rows, made), column == self.__m_column)
            entries = self.__m_history.m_entries(self.__m_column)
            self.__m_entry = entry = self.__m_choose(entries)
            self.__m_show_trainings(entries)
            self.__m_place()
            if entry is None:
                self.__m_title.configure(text="")
                self.__m_facts.configure(text="Its trainings appear here once they begin.")
                self.__m_table.m_show("", [])
                self.__m_progress.m_show([])
                self.__m_scores.m_show([])
                self.__m_network.m_show(None, self.NOTHING)
                return True
            row = self.__m_history.m_row(entry, self.__m_column)
            self.__m_records = self.__m_store.m_read_history(Path(entry["folder"]))
            self.__m_table.m_show(entry["key"], self.__m_records)
            name = self.__m_view.get()
            if name == self.PROGRESS:
                same = [one for one in entries if one["program"] == entry["program"]
                        and (one["home"] is None or one["folder"] == one["home"].m_path)]
                self.__m_steps = Models_Curve(self.__m_store, list(reversed(same)))
                self.__m_progress.m_show(self.__m_steps)
            elif name == self.WINNERS:
                self.__m_scores.m_show(self.__m_records, self.__m_generation)
            elif not self.__m_is_gru():
                again, self.__m_drawn = self.__m_drawn != name, name
                return self.__m_crowd.m_show(row, self.__m_records, again)
            else:
                self.__m_show_grus()
            return self.__m_draw(entry, row)
        except Exception:
            return False
        finally:
            pass

    def __m_show_trainings(self, entries: list[dict[str, Any]]) -> bool:
        """Fill the list on the left, program by program."""
        try:
            lines: list[tuple[str, tuple[str, ...], str]] = [
                (self.NEWEST, ("Newest, followed", "", ""), "quiet"),
                (self.FRONT, ("Front runner", "", ""), "good"),
            ]
            before = 0
            for entry in entries:
                number = entry["program"]
                if number != before:
                    head = f"Program {number}"
                    lines.append((f"{PickList.HEAD}{number}", (head, "", ""), "head"))
                    before = number
                lines.append(Models_Line(entry))
            return self.__m_trainings.m_show(lines, self.__m_picked)
        except Exception:
            raise
        finally:
            pass

    def __m_draw(self, entry: dict[str, Any], row: dict[str, Any]) -> bool:
        """Draw the front runner of the training, or the winner of the picked generation."""
        try:
            index = self.__m_generation
            winner = 0 <= index < len(self.__m_records) and "step" not in self.__m_records[index]
            newest = not winner and self.__m_whose == self.GENERATION
            if newest and self.__m_draw_newest(entry, row):
                return True
            if not winner and row["best"] is None and row["state"] in SpecialistRound.AT_WORK and (
                self.__m_store.m_read_model(Path(entry["folder"])) is None
            ):
                return self.__m_draw_start(entry, row)
            mark = (entry["key"], index if winner else -1, row["best"], row["state"], row["done"])
            if mark == self.__m_drawn:
                return True
            self.__m_drawn = mark
            title = row["name"]
            if winner:
                number = int(self.__m_records[index]["generation"])
                genome = EvolutionRunFolder(Path(entry["folder"])).m_read_genome(number)
                times = MethodHandover.s_Times(Path(entry["folder"]))
                self.__m_say(f"{title} \u00b7 winner of generation {number:,}", entry, row,
                             self.__m_records[index])
                view = Network_From_Genome(genome, times) if genome is not None else None
                self.__m_network.m_show(view, "The winner of this generation was not kept")
                return True
            model = self.__m_store.m_read_model(Path(entry["folder"]))
            self.__m_say(title if entry["title"] == "Front runner" else f"{title} \u00b7 its best",
                         entry, row, None)
            view = Network_From_Model(model) if model is not None else None
            self.__m_network.m_show(view, self.NOTHING)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_draw_newest(self, entry: dict[str, Any], row: dict[str, Any]) -> bool:
        """Draw the best network tested so far in the newest generation; False without one."""
        try:
            link = EvolutionRunFolder(Path(entry["folder"]))
            page = Models_Newest(link, self.__m_records)
            if page is None:
                return False
            number = page["generation"]
            self.__m_title.configure(text=f"{row['name']} \u00b7 best of generation {number:,}")
            self.__m_facts.configure(text=Models_Leader(entry, page))
            mark = ("leader", entry["key"], number, page["error"])
            if mark != self.__m_drawn:
                self.__m_drawn, network = mark, page["network"]
                times = MethodHandover.s_Times(link.m_path)
                self.__m_network.m_show(Network_From_Model(network) if isinstance(network, dict)
                                        else Network_From_Genome(network, times))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_draw_start(self, entry: dict[str, Any], row: dict[str, Any]) -> bool:
        """Draw the network that a training begins with, until it has one of its own."""
        try:
            step = entry["home"].m_step() if entry["home"] is not None else None
            known = self.__m_column in TrainingProgram.SOUNDS and not (step and step.m_fresh)
            start = self.__m_history.m_front(self.__m_column) if known else None
            model = self.__m_store.m_read_model(Path(start["folder"])) if start else None
            self.__m_title.configure(text=f"{row['name']} \u00b7 " + (
                "the network it starts from" if model else "no network yet"))
            self.__m_facts.configure(text=Models_Waiting(entry, row, start if model else None))
            mark = ("start", entry["key"], str(start and start["folder"]))
            if mark != self.__m_drawn:
                self.__m_drawn = mark
                self.__m_network.m_show(Network_From_Model(model) if model else None, self.NOTHING)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_say(
        self, title: str, entry: dict[str, Any], row: dict[str, Any],
        record: dict[str, Any] | None,
    ) -> bool:
        """Show the title and the facts."""
        try:
            self.__m_title.configure(text=title)
            self.__m_facts.configure(text=Models_Facts(
                self.__m_column, entry, row, record,
                self.__m_history.m_programs().get(entry["program"], ""),
            ))
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_met(self, genome: Any, title: str, facts: str) -> bool:
        """A network was picked in the population."""
        try:
            if self.__m_view.get() != self.POPULATION:
                return False  # read in the background; meanwhile the view has changed
            self.__m_title.configure(text=title)
            self.__m_facts.configure(text=facts)
            times = MethodHandover.s_Times(Path(self.__m_entry["folder"])) if self.__m_entry else ()
            view = Network_From_Genome(genome, times) if genome is not None else None
            self.__m_network.m_show(view, PopulationView.GONE if facts else "")
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_show_grus(self) -> bool:
        """List every GRU of the shown training."""
        try:
            folder = Path(self.__m_entry["folder"]) if self.__m_entry else Path()
            count = len(list((folder / CandidateLog.FOLDER).glob("*.json")))
            if self.__m_drawn is None or count != len(self.__m_candidates):
                self.__m_candidates = CandidateLog(folder).m_read()
            best = min((one["error"] for one in self.__m_candidates), default=0.0)
            return self.__m_grus.m_show([
                (str(place), (f"Generation {one['generation']}, network {one['place']}",
                              f"{one['error']:.3f}", str(one["origin"])),
                 "good" if one["error"] == best else "")
                for place, one in enumerate(self.__m_candidates)
            ])
        except Exception:
            return False
        finally:
            pass

    def __m_pick_gru(self, key: str) -> bool:
        """Draw one of the GRUs."""
        try:
            one = self.__m_candidates[int(key)]
            self.__m_title.configure(
                text=f"GRU of generation {one['generation']}, network {one['place']}"
            )
            self.__m_facts.configure(text=f"Error {one['error']:.3f}\nCame from {one['origin']}")
            self.__m_network.m_show(Network_From_Model(one))
            return True
        except Exception:
            return False
        finally:
            pass
