"""The models viewer: progress, history, front runner and every single network."""

from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.batch_log import BatchLog
from tools.vad_training.drawn_network import DrawnNetwork
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.favourite_button import FavouriteButton
from tools.vad_training.gpu_priority import GpuPriority
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.model_card import ModelCard
from tools.vad_training.model_history import ModelHistory
from tools.vad_training.models_page.utils import (
    Models_Batch,
    Models_Card,
    Models_Cards,
    Models_Curve,
    Models_Facts,
    Models_Favourite,
    Models_Kept,
    Models_Leader,
    Models_Newest,
    Models_Panel,
    Models_Scored,
    Models_Trainings,
    Models_Waiting,
    Models_Work,
)
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.pick_list import PickList
from tools.vad_training.population_view import PopulationView
from tools.vad_training.restart_button import RestartButton
from tools.vad_training.run_charts import RunCharts
from tools.vad_training.run_lists import RunLists
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_program import TrainingProgram


class ModelsPage:
    """Above the six networks; left all trainings of the picked one; in the middle a network with
    its points and size, and a chart to pick others from; right what else is known about it and
    the winner of every generation.

    Without a choice the newest training is followed. The switch above the drawing says whose best
    network is drawn: the whole training's, or that of its newest generation, complete or not.
    """

    PROGRESS: str = RunCharts.PROGRESS
    WINNERS: str = RunCharts.WINNERS
    POPULATION: str = RunCharts.POPULATION
    NEWEST: str = "newest"
    FRONT: str = "front"
    NOTHING: str = "No network yet"
    RUNNER: str = "Best of runner"
    GENERATION: str = "Best of generation"
    LOST: str = "This network was not kept: its training began with an earlier version"

    def __init__(
        self, parent: Any, store: EvolutionRunStore, special: SpecialistRound, scale: float,
        data_dir: Path,
    ) -> None:
        """Build the page inside parent; data_dir has the scenes that judge a network."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_store: EvolutionRunStore = store
            self.__m_special: SpecialistRound = special
            self.__m_history: ModelHistory = ModelHistory(special, store)
            self.m_column: str = TrainingProgram.COLUMNS[0]
            self.__m_picked: str = self.NEWEST
            self.__m_generation: int = -1
            self.__m_whose: str = self.RUNNER
            self.__m_entry: dict[str, Any] | None = None
            self.__m_records: list[dict[str, Any]] = []
            self.__m_steps: list[dict[str, Any]] = []
            self.__m_batch: tuple[int, int] | None = None
            self.__m_favourite: LikedNetwork | None = None
            self.__m_drawn: Any = None
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(1, weight=1)
            self.m_frame.grid_rowconfigure(1, weight=1)
            self.__m_cards: dict[str, ModelCard] = Models_Cards(
                self.__m_ui, self.m_frame, self.m_open, self.m_first)
            left = Models_Panel(self.__m_ui, self.m_frame, 0, (0, 10), 290)
            self.__m_trainings: PickList = PickList(
                left, (("Training", 126), ("Method", 58), ("Points", 58)), self.m_pick)
            self.__m_trainings.m_frame.grid(row=0, column=0, sticky="nsew", padx=(10, 4), pady=10)
            left.grid_rowconfigure(0, weight=1)
            self.__m_restart: RestartButton = RestartButton(
                left, special, lambda: self.m_open(self.m_column))
            self.__m_restart.m_frame.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))
            self.__m_build_middle(scale, data_dir)
            right = Models_Panel(self.__m_ui, self.m_frame, 2, (10, 0), 300)
            right.grid_rowconfigure(0, weight=1)
            self.__m_lists: RunLists = RunLists(
                right, special, self.m_generation, self.m_batch, self.m_favourite,
                lambda neurons: self.__m_drawing.m_neurons(neurons))
            self.__m_lists.m_frame.grid(row=0, column=0, sticky="nsew", padx=(12, 4), pady=10)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ModelsPage: {exc}") from exc
        finally:
            pass

    def m_first(self, column: str) -> bool:
        """Give the training of a network priority over the others, or take it back."""
        try:
            GpuPriority(self.__m_special.m_root).m_toggle(column)
            return self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_build_middle(self, scale: float, data_dir: Path) -> bool:
        """The network above, the three charts in one place below."""
        try:
            panel = Models_Panel(self.__m_ui, self.m_frame, 1, (0, 0))
            self.__m_charts: RunCharts = RunCharts(
                panel, scale, 3, self.m_turn, self.__m_pick_step, self.m_generation, self.__m_met,
                self.__m_pick_gru, self.__m_special.m_root,
                lambda trait: self.__m_drawing.m_mark(trait), lambda: self.__m_drawing.m_tell())
            self.__m_like: FavouriteButton = FavouriteButton(
                self.__m_charts.m_head, self.__m_special, self.__m_show_favourites)
            self.__m_like.m_frame.grid(row=0, column=1, sticky="e")
            self.__m_drawing: DrawnNetwork = DrawnNetwork(
                panel, scale, data_dir, self.__m_like,
                lambda facts: self.__m_lists.m_facts.configure(text=facts),
                lambda network, folder: self.__m_lists.m_traits.m_show(network, folder))
            self.__m_switch: Any = RunCharts.s_Switch(
                self.__m_ui, self.__m_drawing.m_head, [self.RUNNER, self.GENERATION], self.m_whose)
            self.__m_switch.grid(row=0, column=1, sticky="e", padx=(10, 0))
            self.__m_place()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_whose(self, name: str) -> bool:
        """Draw the best network of the training or of its newest generation from now on."""
        try:
            self.__m_whose = name
            self.__m_forget()
            self.__m_charts.m_leave(self.PROGRESS)
            return self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_place(self) -> bool:
        """Show the chart that is picked."""
        try:
            picked = (self.__m_generation >= 0 or self.__m_batch or self.__m_favourite
                      or self.__m_charts.m_get() == self.POPULATION)
            whose = "" if picked else self.__m_whose  # another network is drawn: neither is on
            if self.__m_switch.get() != whose:
                self.__m_switch.set(whose)
            return self.__m_charts.m_place(self.__m_is_gru())
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_is_gru(self) -> bool:
        """True when the shown training made GRUs, which have no evolved population."""
        try:
            return self.__m_entry is not None and self.__m_entry["method"] == T.METHODS["gru"][0]
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_open(self, column: str, key: str = "") -> bool:
        """Show another of the six networks, and one of its trainings or the newest."""
        try:
            self.m_column, self.__m_picked = column, key or self.NEWEST
            self.__m_forget()
            return self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_pick(self, key: str) -> bool:
        """Show a training."""
        try:
            self.__m_picked = key
            self.__m_forget()
            return self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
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
            self.__m_charts.m_set(name)
            self.__m_drawn = None
            if name == self.POPULATION:
                self.__m_forget()
            return self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_generation(self, index: int) -> bool:
        """Show the winner of a generation of the shown training."""
        try:
            if self.__m_entry is None or index == self.__m_generation:
                return False
            self.__m_forget()
            if self.__m_picked == self.NEWEST:  # stay here when the next training begins
                self.__m_picked = self.__m_entry["key"]
            self.__m_generation, self.__m_drawn = index, None
            self.__m_charts.m_leave(self.WINNERS)
            self.__m_lists.m_table.m_select(index)
            return self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_choose(self, entries: list[dict[str, Any]]) -> dict[str, Any] | None:
        """Return the training to show."""
        try:
            front = self.__m_history.m_front(self.m_column)
            known = {entry["key"]: entry for entry in entries} | {self.FRONT: front}
            if known.get(self.__m_picked) is not None:
                return known[self.__m_picked]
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
            favourite = GpuPriority(self.__m_special.m_root).m_get()
            for column, card in self.__m_cards.items():
                made = [one for one in self.__m_history.m_entries(column) if one["program"] == now]
                card.m_show(*Models_Card(column, rows, made), column == self.m_column,
                            *Models_Work(column, rows, favourite))
            column = self.m_column
            self.__m_restart.m_show(column)
            self.__m_show_favourites()
            entries = [Models_Scored(one, column, rows, now)
                       for one in self.__m_history.m_entries(column)]
            found = self.__m_choose(entries)
            self.__m_entry = entry = found and Models_Scored(found, column, rows, now)
            self.__m_trainings.m_show(
                Models_Trainings(entries, self.NEWEST, self.FRONT), self.__m_picked)
            self.__m_place()
            if entry is None:
                self.__m_lists.m_show(None, [])
                self.__m_charts.m_traits.m_show(column, RestartButton.s_Title(column), "")
                self.__m_charts.m_progress.m_show([])
                self.__m_charts.m_scores.m_show([])
                self.__m_drawing.m_none(
                    column, "Its trainings appear here once they begin.", self.NOTHING)
                return True
            row = self.__m_history.m_row(entry, self.m_column)
            self.__m_records = self.__m_store.m_read_history(Path(entry["folder"]))
            self.__m_lists.m_show(entry, self.__m_records, row)
            name = self.__m_charts.m_get()
            if name == self.PROGRESS:
                same = [one for one in entries if one["program"] == entry["program"]
                        and (one["home"] is None or one["folder"] == one["home"].m_path)]
                self.__m_steps = Models_Curve(self.__m_store, list(reversed(same)))
                self.__m_charts.m_progress.m_show(self.__m_steps)
            elif name == self.WINNERS:
                self.__m_charts.m_scores.m_show(self.__m_records, self.__m_generation)
            elif name == RunCharts.TRAITS:
                self.__m_charts.m_traits.m_show(column, RestartButton.s_Title(column), row["name"])
            elif not self.__m_is_gru():
                again, self.__m_drawn = self.__m_drawn != name, name
                return self.__m_charts.m_crowd.m_show(row, self.__m_records, again)
            else:
                self.__m_charts.m_grus.m_show(Path(entry["folder"]), self.__m_drawn is None)
            return self.__m_draw(entry, row)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_draw(self, entry: dict[str, Any], row: dict[str, Any]) -> bool:
        """Draw the front runner of the training, or the winner of the picked generation."""
        try:
            if self.__m_favourite is not None:
                return self.__m_draw_favourite(entry, self.__m_favourite)
            if self.__m_batch is not None:
                return self.__m_draw_batch(entry, row, *self.__m_batch)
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
                self.__m_drawing.m_say(
                    f"{title} \u00b7 winner of generation {number:,}",
                    Models_Facts(self.m_column, entry, row, self.__m_records[index]))
                return self.__m_drawing.m_measure(
                    self.m_column, entry, genome, "The winner of this generation was not kept")
            model = self.__m_store.m_read_model(Path(entry["folder"]))
            self.__m_drawing.m_say(
                title if entry["title"] == "Front runner" else f"{title} \u00b7 its best",
                Models_Facts(self.m_column, entry, row, None,
                             self.__m_history.m_programs().get(entry["program"], "")))
            return self.__m_drawing.m_known(
                self.m_column, entry["goals"], entry["values"], model,
                EvolutionRunFolder(Path(entry["folder"])).m_read_genome(), entry["folder"],
                self.NOTHING, row["size"])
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
            self.__m_drawing.m_say(f"{row['name']} \u00b7 best of generation {number:,}",
                                   Models_Leader(entry, page))
            mark = ("leader", entry["key"], number, page["error"], len(self.__m_records))
            if mark != self.__m_drawn:
                self.__m_drawn, network = mark, page["network"]
                self.__m_drawing.m_measure(
                    self.m_column, entry, network, judged=Models_Kept(link, page))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_draw_start(self, entry: dict[str, Any], row: dict[str, Any]) -> bool:
        """Draw the network that a training begins with, until it has one of its own."""
        try:
            step = entry["home"].m_step() if entry["home"] is not None else None
            known = self.m_column in TrainingProgram.SOUNDS and not (step and step.m_fresh)
            start = self.__m_history.m_front(self.m_column) if known else None
            model = self.__m_store.m_read_model(Path(start["folder"])) if start else None
            self.__m_drawing.m_say(f"{row['name']} \u00b7 " + (
                "the network it starts from" if model else "no network yet"),
                Models_Waiting(entry, row, start if model else None))
            mark = ("start", entry["key"], str(start and start["folder"]))
            if mark != self.__m_drawn:
                self.__m_drawn = mark
                home = str(start["folder"]) if start else ""
                self.__m_drawing.m_known(
                    self.m_column, entry["goals"], start["values"] if start and model else {},
                    model, EvolutionRunFolder(Path(home)).m_read_genome() if home else None, home,
                    self.NOTHING)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_met(self, genome: Any, title: str, facts: str) -> bool:
        """A network was picked in the population."""
        try:
            if self.__m_charts.m_get() != self.POPULATION:
                return False  # read in the background; meanwhile the view has changed
            self.__m_drawing.m_say(title, facts)
            return self.__m_drawing.m_measure(
                self.m_column, self.__m_entry, genome, PopulationView.GONE if facts else "",
                self.__m_charts.m_crowd.m_size())
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_pick_gru(self, title: str, facts: str, network: dict[str, Any]) -> bool:
        """Draw one of the GRUs."""
        try:
            self.__m_drawing.m_say(title, facts)
            return self.__m_drawing.m_measure(self.m_column, self.__m_entry, network)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_batch(self, batch: int, generation: int) -> bool:
        """Draw the best network that a batch, from 0, had in a generation."""
        try:
            if self.__m_entry is None:
                return False
            if self.__m_picked == self.NEWEST:  # stay here when the next training begins
                self.__m_picked = self.__m_entry["key"]
            self.__m_batch, self.__m_generation, self.__m_drawn = (batch, generation), -1, None
            self.__m_favourite = None
            self.__m_charts.m_leave(self.PROGRESS)
            return self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_draw_batch(
        self, entry: dict[str, Any], row: dict[str, Any], batch: int, generation: int
    ) -> bool:
        """Draw the network that was picked in the list of batches."""
        try:
            mark = ("batch", entry["key"], batch, generation)
            if mark == self.__m_drawn:
                return True
            self.__m_drawn, folder = mark, Path(entry["folder"])
            pages = BatchLog.s_Read(folder, generation)[batch : batch + 1]
            self.__m_drawing.m_say(
                f"{row['name']} \u00b7 batch {batch + 1}, generation {generation:,}",
                Models_Batch(entry, pages))
            return self.__m_drawing.m_measure(
                self.m_column, entry, pages[0]["network"] if pages else None, self.LOST)
        except Exception:
            raise
        finally:
            pass

    def __m_show_favourites(self) -> bool:
        """Bring the list and the button up to date."""
        try:
            mark = self.__m_favourite.m_mark if self.__m_favourite else ""
            self.__m_like.m_refresh()
            return self.__m_lists.m_favourites.m_show(self.m_column, mark)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_favourite(self, liked: LikedNetwork) -> bool:
        """Draw a favourite from the list."""
        try:
            self.__m_forget()
            self.__m_charts.m_leave(self.PROGRESS)
            self.__m_favourite = liked
            return self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_draw_favourite(self, entry: dict[str, Any], liked: LikedNetwork) -> bool:
        """Draw it with the title that it was liked under, judged like the shown training."""
        try:
            mark = ("favourite", entry["key"], liked.m_mark)
            if mark == self.__m_drawn:
                return True
            self.__m_drawn = mark
            home = liked.m_folder if Path(liked.m_folder).is_dir() else entry["folder"]
            self.__m_drawing.m_say(liked.m_origin, Models_Favourite(liked.m_genome))
            return self.__m_drawing.m_measure(
                self.m_column, {**entry, "folder": home}, liked.m_genome)
        except Exception:
            raise
        finally:
            pass

    def __m_forget(self) -> bool:
        """Follow the training again instead of a network that was picked."""
        try:
            self.__m_generation, self.__m_batch, self.__m_drawn = -1, None, None
            self.__m_favourite = None
            return self.__m_lists.m_batches.m_clear()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
