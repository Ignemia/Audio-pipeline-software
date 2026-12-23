"""Every round of training, the current and the earlier ones, behind one selector."""

from collections.abc import Callable
from typing import Any

from tools.vad_training.evolution_overview_tab import EvolutionOverviewTab
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.round_length_bar import RoundLengthBar
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.window_memory import WindowMemory


class RoundsTab:
    """Pick a round to see its runs, networks and curves. A new round files the current one."""

    CHOSEN: str = "round"

    def __init__(
        self, parent: Any, store: EvolutionRunStore, scale: float,
        on_edit: Callable[..., Any], on_start: Callable[[dict[str, Any]], Any],
        on_message: Callable[[str], Any], memory: WindowMemory,
    ) -> None:
        """Selector and summary above, the round's runs below."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_store: EvolutionRunStore = store
            self.__m_memory: WindowMemory = memory
            self.__m_on_message: Callable[[str], Any] = on_message
            self.__m_sure: bool = False
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_frame.grid_rowconfigure(1, weight=1)
            bar = ui.CTkFrame(
                self.m_frame, fg_color=T.PANEL, corner_radius=12, border_width=1,
                border_color=T.BORDER,
            )
            bar.grid(row=0, column=0, sticky="ew", pady=(0, 12))
            bar.grid_columnconfigure(2, weight=1)
            ui.CTkLabel(bar, text="Round", font=T.s_Font(13), text_color=T.MUTED).grid(
                row=0, column=0, padx=(16, 8), pady=10
            )
            self.__m_menu: Any = ui.CTkOptionMenu(
                bar, values=["-"], command=self.__m_choose, width=210, height=32,
                font=T.s_Font(13), fg_color=T.RAISED, button_color=T.BORDER,
                button_hover_color=T.ACCENT, dropdown_fg_color=T.RAISED,
                dropdown_font=T.s_Font(13),
            )
            self.__m_menu.grid(row=0, column=1)
            self.__m_summary: Any = ui.CTkLabel(
                bar, text="", font=T.s_Font(12), text_color=T.MUTED, anchor="w"
            )
            self.__m_summary.grid(row=0, column=2, sticky="ew", padx=16)
            self.__m_new: Any = ui.CTkButton(
                bar, text="New round", command=self.__m_press_new, height=32, width=130,
                corner_radius=8, font=T.s_Font(12), fg_color="transparent", border_width=1,
                border_color=T.ACCENT, hover_color=T.RAISED,
            )
            self.__m_new.grid(row=0, column=3, padx=(0, 12))
            length = RoundLengthBar(bar, RoundClock(store), on_message)
            length.m_frame.grid(row=1, column=0, columnspan=4, sticky="w", padx=16, pady=(0, 10))
            self.__m_page: EvolutionOverviewTab = EvolutionOverviewTab(
                self.m_frame, store, "Rounds", scale, on_edit, on_start, on_message, memory
            )
            self.__m_page.m_frame.grid(row=1, column=0, sticky="nsew")
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize RoundsTab: {exc}") from exc
        finally:
            pass

    def m_refresh(self, busy: bool) -> bool:
        """Show the chosen round as it is now."""
        try:
            rounds = self.__m_store.m_read_rounds()
            names = [name for name, _ in rounds]
            if not names:
                return False
            if names != self.__m_menu.cget("values"):
                self.__m_menu.configure(values=names)
            chosen = self.__m_memory.m_get(self.CHOSEN)
            shown = chosen if chosen in names else names[min(1, len(names) - 1)]
            self.__m_menu.set(shown)
            rows = sorted(
                dict(rounds)[shown], key=lambda row: (
                    TeacherRating.s_Is(row["spec"]), -(row["rating"] or row["auc"] or 0.0)
                ),
            )
            rated = [row for row in rows if row["rating"] is not None]
            text = f"{len(rated)} networks"
            rated = [row for row in rated if not TeacherRating.s_Is(row["spec"])]
            if rated:
                text += (
                    f" \u00b7 best: {rated[0]['name']} with rating {100 * rated[0]['rating']:.1f}"
                    f" (opening error {100 * (1.0 - rated[0]['auc']):.1f} %; right kind: "
                    f"{TrainingRating.s_DescribeKinds(rated[0]['facts'])})"
                )
            self.__m_summary.configure(text=text)
            self.__m_new.configure(state="disabled" if busy else "normal")
            return self.__m_page.m_refresh(rows)
        except Exception:
            return False
        finally:
            pass

    def __m_choose(self, name: str) -> bool:
        """Another round was picked."""
        try:
            self.__m_memory.m_set(self.CHOSEN, name)
            self.__m_page.m_forget()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_press_new(self) -> bool:
        """Ask once, then file the current round away."""
        try:
            if not self.__m_sure:
                self.__m_sure = True
                self.__m_new.configure(text="Really start it?")
                self.m_frame.after(4000, self.__m_calm)
                return False
            number = self.__m_store.m_new_round()
            self.__m_calm()
            self.__m_memory.m_set(self.CHOSEN, f"Round {number - 1}")
            self.__m_on_message(
                f"Round {number} is planned. Round {number - 1} stays here with all its networks."
            )
            return True
        except ValueError as exc:
            self.__m_calm()
            return not self.__m_on_message(str(exc))
        finally:
            pass

    def __m_calm(self) -> bool:
        """Take back the question on the button."""
        try:
            self.__m_sure = False
            self.__m_new.configure(text="New round")
            return True
        except Exception:
            return False
        finally:
            pass
