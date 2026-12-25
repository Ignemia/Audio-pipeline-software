"""The page for the specialists: four networks with one question each, and what they become."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import Network_From_Model
from tools.vad_training.run_card import RunCard
from tools.vad_training.specialist_exam import SpecialistExam
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.window_memory import WindowMemory


class SpecialistsTab:
    """Its own Start and Stop above, the runs on the left, the picked network on the right.

    The number on a specialist's card is how often it is right, on the joined networks the usual
    rating. Training starts by the button only.
    """

    START: str = "Start specialists"
    STOP: str = "Stop specialists"
    RUNNERS: str = "specialists_runners"  # names in the window's memory
    MINUTES: str = "specialists_minutes"
    HINT: str = (
        "Each network learns one question: is this my sound? Then all four are joined, and the "
        "result is made smaller. Target: right in {goal:.0%} of the moments, better {hoped:.0%}."
    )
    EMPTY: str = "Press Start specialists to train the first four networks"

    def __init__(
        self, parent: Any, store: EvolutionRunStore, data_dir: Path, scale: float,
        on_message: Callable[[str], Any], memory: WindowMemory,
    ) -> None:
        """Build the page inside parent."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_store: EvolutionRunStore = store
            self.__m_round: SpecialistRound = SpecialistRound(store, data_dir)
            self.__m_on_message: Callable[[str], Any] = on_message
            self.__m_memory: WindowMemory = memory
            self.__m_picked: str = ""
            self.__m_drawn: Any = None
            self.__m_cards: list[RunCard] = []
            self.__m_rows: list[dict[str, Any]] = []
            self.m_frame: Any = self.__m_ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(1, weight=1)
            self.m_frame.grid_rowconfigure(1, weight=1)
            self.__m_build_bar()
            self.__m_side: Any = self.__m_ui.CTkScrollableFrame(
                self.m_frame, width=250, fg_color="transparent", scrollbar_button_color=T.APP
            )
            self.__m_side.grid(row=1, column=0, sticky="nsew", padx=(0, 10))
            self.__m_side.grid_columnconfigure(0, weight=1)
            panel = self.__m_ui.CTkFrame(
                self.m_frame, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER,
            )
            panel.grid(row=1, column=1, sticky="nsew")
            panel.grid_columnconfigure(0, weight=1)
            panel.grid_rowconfigure(2, weight=1)
            self.__m_title: Any = self.__m_ui.CTkLabel(
                panel, text="", font=T.s_Font(17, True), text_color=T.TEXT, anchor="w"
            )
            self.__m_title.grid(row=0, column=0, sticky="ew", padx=18, pady=(14, 0))
            self.__m_note: Any = self.__m_ui.CTkLabel(
                panel, text="", font=T.s_Font(12), text_color=T.MUTED, anchor="w", justify="left"
            )
            self.__m_note.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 8))
            self.__m_network: NetworkCanvas = NetworkCanvas(panel, scale)
            self.__m_network.m_widget.grid(row=2, column=0, sticky="nsew", padx=2, pady=(0, 10))
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SpecialistsTab: {exc}") from exc
        finally:
            pass

    def __m_build_bar(self) -> bool:
        """Explanation, runners, minutes and the button."""
        try:
            ui = self.__m_ui
            bar = ui.CTkFrame(
                self.m_frame, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER,
            )
            bar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
            bar.grid_columnconfigure(0, weight=1)
            ui.CTkLabel(
                bar, font=T.s_Font(12), text_color=T.MUTED, anchor="w", justify="left",
                wraplength=640,
                text=self.HINT.format(goal=SpecialistExam.GOAL, hoped=SpecialistExam.HOPED),
            ).grid(row=0, column=0, sticky="ew", padx=16, pady=10)
            ui.CTkLabel(bar, text="Runners", font=T.s_Font(12), text_color=T.MUTED).grid(
                row=0, column=1, padx=(8, 6)
            )
            counts = [str(count + 1) for count in range(len(SpecialistRound.ORDER))]
            self.__m_runners: Any = ui.CTkOptionMenu(
                bar, values=counts, width=52, height=30, fg_color=T.RAISED,
                button_color=T.RAISED, button_hover_color=T.ACCENT, font=T.s_Font(13),
                dropdown_fg_color=T.RAISED,
            )
            kept = str(self.__m_memory.m_get(self.RUNNERS, SpecialistRound.RUNNERS))
            self.__m_runners.set(kept if kept in counts else str(SpecialistRound.RUNNERS))
            self.__m_runners.grid(row=0, column=2)
            ui.CTkLabel(bar, text="Minutes each", font=T.s_Font(12), text_color=T.MUTED).grid(
                row=0, column=3, padx=(14, 6)
            )
            self.__m_minutes: Any = ui.CTkEntry(
                bar, width=58, height=30, font=T.s_Font(13), fg_color=T.RAISED,
                border_color=T.BORDER, justify="center",
            )
            minutes = self.__m_memory.m_get(self.MINUTES, SpecialistRound.MINUTES)
            self.__m_minutes.insert(0, f"{float(minutes):g}")
            self.__m_minutes.grid(row=0, column=4)
            self.__m_go: Any = ui.CTkButton(
                bar, text=self.START, command=self.m_press, height=34, width=140, corner_radius=8,
                font=T.s_Font(13, True), fg_color=T.ACCENT, hover_color=T.ACCENT_LIGHT,
            )
            self.__m_go.grid(row=0, column=5, padx=(16, 12))
            return True
        except Exception:
            raise
        finally:
            pass

    def m_press(self) -> bool:
        """The button: start or stop, whichever it says."""
        try:
            return self.m_stop() if self.__m_round.m_is_active() else self.m_start()
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> bool:
        """Start or continue a round with the values in the bar; says why when it cannot."""
        try:
            text = self.__m_minutes.get().strip().replace(",", ".")
            try:
                minutes = float(text)
            except ValueError:
                minutes = 0.0
            if not 1.0 <= minutes <= 1000.0:
                self.__m_on_message(f"Minutes each: '{text}' is not a number from 1 to 1000.")
                return False
            runners = int(self.__m_runners.get())
            self.__m_memory.m_set(self.RUNNERS, runners)
            self.__m_memory.m_set(self.MINUTES, minutes)
            problem = self.__m_round.m_start(runners, minutes)
            self.__m_on_message(problem or "The specialists train, even if you close this window.")
            self.m_refresh()
            return not problem
        except Exception as exc:
            self.__m_on_message(f"Could not start: {exc}")
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop the round; the next start goes on from there."""
        try:
            self.__m_on_message("Every specialist saves itself, then stops. Start goes on later.")
            return self.__m_round.m_stop()
        except Exception:
            return False
        finally:
            pass

    def m_refresh(self) -> bool:
        """Show the newest state of every run and draw the picked network when it changed."""
        try:
            busy = self.__m_round.m_is_active()
            self.__m_go.configure(
                text=self.STOP if busy else self.START, fg_color=T.RAISED if busy else T.ACCENT,
                hover_color=T.BORDER if busy else T.ACCENT_LIGHT,
            )
            rows = [self.s_Row(row) for row in self.__m_round.m_specialists()]
            if rows:
                rows += [self.__m_round.m_result(name)
                         for name in (SpecialistRound.JOINED, SpecialistRound.SMALL)]
            self.__m_rows = rows
            while len(self.__m_cards) < len(rows):
                place = len(self.__m_cards)
                card = RunCard(self.__m_side, lambda place=place: self.m_pick(place))
                card.m_frame.grid(row=place, column=0, sticky="ew", pady=(0, 8))
                self.__m_cards.append(card)
            folders = [row["folder"] for row in rows]
            if rows and self.__m_picked not in folders:
                self.__m_picked = folders[0]
            for card, row in zip(self.__m_cards, rows, strict=False):
                card.m_show(row, row["folder"] == self.__m_picked)
            return self.__m_show_picked()
        except Exception as exc:
            self.__m_on_message(f"Could not read the specialists: {exc}")
            return False
        finally:
            pass

    def m_pick(self, place: int) -> bool:
        """Show the network of a card."""
        try:
            self.__m_picked = self.__m_rows[place]["folder"]
            return self.m_refresh()
        except IndexError:
            return False
        finally:
            pass

    @staticmethod
    def s_Row(row: dict[str, Any]) -> dict[str, Any]:
        """Return a specialist's row with the share of right moments as its number."""
        try:
            exam, facts = row.get("exam"), row["facts"]
            right = exam["right"] if exam else None
            if right is None and facts.get("open_speech") is not None:  # while it trains
                right = 0.5 * (facts["open_speech"] + 1.0 - facts["open_noise"])
            if right is None:
                return row
            reached = right >= SpecialistExam.GOAL
            words = "target reached" if reached else f"target {SpecialistExam.GOAL:.0%}"
            return {**row, "rating": right, "ended": f"Right in {right:.1%} \u00b7 {words}"}
        except (KeyError, TypeError):
            return row
        finally:
            pass

    @staticmethod
    def s_Describe(row: dict[str, Any]) -> str:
        """Return what is known about a network, in words."""
        try:
            exam, facts = row.get("exam"), row["facts"]
            if exam and exam["own"] is not None:
                others = ", ".join(
                    f"{'noise' if name == 'none' else name} {share:.0%}"
                    for name, share in exam["refused"].items() if share is not None
                )
                return f"Recognises its sound in {exam['own']:.0%} \u00b7 refuses {others}"
            if not facts:
                return row["at"]
            if "exam" in row:
                return (f"{row['at']} \u00b7 recognises its sound in {facts['open_speech']:.0%}, "
                        f"refuses everything else in {1.0 - facts['open_noise']:.0%}")
            return (f"{row['at']} \u00b7 opening error {100 * facts['opening_error']:.1f} % \u00b7 "
                    f"{TrainingRating.s_DescribeKinds(facts)}")
        except (KeyError, TypeError):
            return ""
        finally:
            pass

    def __m_show_picked(self) -> bool:
        """Title, words and drawing of the picked network."""
        try:
            row = next((r for r in self.__m_rows if r["folder"] == self.__m_picked), None)
            if row is None:
                self.__m_title.configure(text="Specialists")
                self.__m_note.configure(text="")
                self.__m_network.m_show(None, self.EMPTY)
                return True
            self.__m_title.configure(text=row["name"])
            self.__m_note.configure(text=self.s_Describe(row))
            mark = (row["folder"], row["best"], row["done"])
            if mark == self.__m_drawn:
                return True
            self.__m_drawn = mark
            model = self.__m_store.m_read_model(Path(row["folder"]))
            if model is None:
                self.__m_network.m_show(None, "Appears once it has a first result")
                return True
            return self.__m_network.m_show(Network_From_Model(model))
        except Exception:
            return False
        finally:
            pass
