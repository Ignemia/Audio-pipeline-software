"""The application for networks that know one sound each, and for the one they become."""

import sys
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.activity_bar import ActivityBar
from tools.vad_training.evaluation_change import EvaluationChange
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.experiment_page import ExperimentPage
from tools.vad_training.fresh_start import FreshStart
from tools.vad_training.general_page import GeneralPage
from tools.vad_training.models_page import ModelsPage
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.process_end import ProcessEnd
from tools.vad_training.quiet_window import QuietWindow
from tools.vad_training.rating_panel import RatingPanel
from tools.vad_training.settings_state import SettingsState
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.stage_pause import StagePause
from tools.vad_training.stages_page import StagesPage
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.undo_bar import UndoBar
from tools.vad_training.window_memory import WindowMemory


class SpecialistStudio:
    """Four pages; training starts by its button only and goes on when the window is closed."""

    REFRESH_MS: int = 1500
    MESSAGE_MS: int = 12_000
    TITLE: str = "Voice specialists"
    STAGES: str = "Settings"
    MODELS: str = "Models"
    GENERAL: str = "General and data"
    TRIAL: str = "Experiment"
    START: str = "Start training"
    GO_ON: str = "Go on"
    STOP: str = "Stop training"
    AGAIN: str = "Repeat with the best"
    OVER: str = "Start over"
    SURE: str = "Really start over?"
    SURE_MS: int = 8000  # to press again
    APPLY: str = "Apply"
    DISCARD: str = "Discard"
    DRAFT: str = ("The changed evaluation is not in use yet. Apply: the trainings it concerns save "
                  "themselves and stop, all kept networks are judged again, then they go on.")
    OLD: str = ("Trainings that run still use the goals and points they began with. Apply: they "
                "save themselves and stop, all kept networks are judged again, then they go on.")
    JUDGING: str = ("The evaluation is changed: trainings save themselves and stop, then the kept "
                    "networks are judged again.")
    FIRST: str = "Press Apply or Discard first: the changed evaluation is not in use yet."
    PAUSE: str = "Pause after this stage"
    TAB: str = "tab"  # name in the window's memory
    SIZE: tuple[int, int] = (1440, 900)
    LEAST: tuple[int, int] = (1240, 760)

    def __init__(self) -> None:
        """Nothing is opened until m_run."""
        try:
            self.m_window: Any = None
            self.m_pages: dict[str, Any] = {}
            self.__m_ui: Any = None
            self.__m_special: SpecialistRound | None = None
            self.__m_memory: WindowMemory = WindowMemory(Path("."))
            self.__m_shown: str = self.STAGES
            self.__m_fading: str = ""
            self.__m_doubt: str = ""  # while Start over waits for the second press
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpecialistStudio") from exc
        finally:
            pass

    def m_run(self, run_folder: str, data_dir: str, close_after_ms: int = 0) -> int:
        """Show the specialists of a runs folder until it is closed; returns the exit code."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            ui.set_appearance_mode("dark")
            runs = Path(run_folder)
            store = EvolutionRunStore(runs)
            self.__m_ui, self.__m_special = ui, SpecialistRound(store, Path(data_dir))
            root = self.__m_special.m_root
            root.mkdir(parents=True, exist_ok=True)
            StudioSettings(root).m_take_methods(runs)
            self.__m_memory = WindowMemory(root)
            QuietWindow.s_Hold()
            window = QuietWindow.s_Open(lambda: ui.CTk(fg_color=T.APP))
            QuietWindow.s_Calm(window)
            window.title(self.TITLE)
            window.geometry("{}x{}".format(*self.SIZE))
            window.minsize(*self.LEAST)
            icon = Path(__file__).with_name("icon.ico")
            if icon.is_file() and sys.platform == "win32":
                window.iconbitmap(str(icon))
            window.grid_columnconfigure(0, weight=1)
            window.grid_rowconfigure(2, weight=1)
            self.m_window = window
            scale = float(ui.ScalingTracker.get_window_scaling(window))
            T.s_StyleTables(window, scale)
            self.__m_build(store, Path(data_dir), scale)
            last = str(self.__m_memory.m_get(self.TAB, self.STAGES))
            self.m_show_tab(last if last in self.m_pages else self.STAGES)
            self.__m_tick()
            if close_after_ms:
                window.after(close_after_ms, window.destroy)
            window.mainloop()
            return 0
        except Exception as exc:
            AppLog.s_Failed(exc, "the specialists' window failed")
            return 1
        finally:
            pass

    def __m_build(self, store: EvolutionRunStore, data_dir: Path, scale: float) -> bool:
        """Header, pages, and a line for messages."""
        try:
            ui, window, special = self.__m_ui, self.m_window, self.__m_special
            if special is None:
                raise RuntimeError("no runs folder")
            head = ui.CTkFrame(window, fg_color="transparent")
            head.grid(row=0, column=0, sticky="ew", padx=20, pady=(14, 12))
            head.grid_columnconfigure(3, weight=1)
            ui.CTkLabel(head, text=self.TITLE, font=T.s_Font(20, True), text_color=T.TEXT).grid(
                row=0, column=0, padx=(2, 26)
            )
            self.__m_tabs: Any = ui.CTkSegmentedButton(
                head, values=[self.MODELS, self.STAGES, self.GENERAL, self.TRIAL], height=34,
                command=self.m_show_tab, font=T.s_Font(13), fg_color=T.PANEL, corner_radius=8,
                selected_color=T.ACCENT, selected_hover_color=T.ACCENT_LIGHT,
                unselected_color=T.PANEL, unselected_hover_color=T.RAISED, text_color=T.TEXT)
            self.__m_tabs.grid(row=0, column=1, sticky="w")
            self.__m_state: Any = ui.CTkLabel(
                head, text="", font=T.s_Font(12), text_color=T.MUTED, anchor="e"
            )
            self.__m_state.grid(row=0, column=3, sticky="ew", padx=14)
            self.m_anew: Any = ui.CTkButton(
                head, text=self.AGAIN, command=self.m_begin, height=34, width=140,
                corner_radius=8, font=T.s_Font(12), fg_color=T.RAISED, hover_color=T.BORDER)
            self.m_anew.grid(row=0, column=4, padx=(0, 10))
            self.m_pause: Any = ui.CTkSwitch(
                head, text=self.PAUSE, command=self.m_change_pause, font=T.s_Font(12),
                progress_color=T.ACCENT, text_color=T.TEXT)
            self.m_pause.grid(row=0, column=4, padx=(0, 14))
            self.m_over: Any = ui.CTkButton(
                head, text=self.OVER, command=self.m_start_over, height=34, width=100,
                corner_radius=8, font=T.s_Font(12), fg_color=T.RAISED, hover_color=T.BORDER)
            self.m_over.grid(row=0, column=5, padx=(0, 10))
            self.m_go: Any = ui.CTkButton(
                head, text=self.START, command=self.m_press, height=34, width=130,
                corner_radius=8, font=T.s_Font(13, True), fg_color=T.ACCENT,
                hover_color=T.ACCENT_LIGHT,
            )
            self.m_go.grid(row=0, column=6)
            self.__m_build_bar()
            body = ui.CTkFrame(window, fg_color="transparent")
            body.grid(row=2, column=0, sticky="nsew", padx=20)
            body.grid_columnconfigure(0, weight=1)
            body.grid_rowconfigure(0, weight=1)
            self.m_pages = {
                self.STAGES: StagesPage(body, special, self.m_say, self.__m_memory),
                self.MODELS: ModelsPage(body, store, special, scale, data_dir),
                self.GENERAL: GeneralPage(
                    body, special, data_dir, scale, self.m_say, self.m_judge_again),
                self.TRIAL: ExperimentPage(body, special, data_dir, scale, self.m_say),
            }
            self.m_undo: UndoBar = UndoBar(
                head, window,
                SettingsState(special, self.m_pages[self.STAGES], self.m_pages[self.GENERAL]),
                self.m_say, self.m_judge_again)
            self.m_undo.m_frame.grid(row=0, column=2, padx=(14, 0))
            self.m_activity: ActivityBar = ActivityBar(window)
            self.m_activity.m_frame.grid(row=3, column=0, sticky="ew", padx=24, pady=(6, 8))
            self.m_status: Any = self.m_activity.m_message
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_build_bar(self) -> bool:
        """The line above the pages that asks to confirm a changed evaluation."""
        try:
            ui = self.__m_ui
            self.m_bar: Any = ui.CTkFrame(
                self.m_window, fg_color=T.PANEL, corner_radius=8, border_width=1,
                border_color=T.WARNING,
            )
            self.m_bar.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
            self.m_bar.grid_columnconfigure(0, weight=1)
            self.m_bar_text: Any = ui.CTkLabel(
                self.m_bar, text="", font=T.s_Font(12), text_color=T.TEXT, anchor="w",
                justify="left",
            )
            self.m_bar_text.grid(row=0, column=0, sticky="ew", padx=14, pady=8)
            self.m_discard: Any = ui.CTkButton(
                self.m_bar, text=self.DISCARD, command=self.m_forget, height=28, width=90,
                corner_radius=8, font=T.s_Font(12), fg_color=T.RAISED, hover_color=T.BORDER,
            )
            self.m_discard.grid(row=0, column=1, padx=(0, 8))
            self.m_apply_button: Any = ui.CTkButton(
                self.m_bar, text=self.APPLY, command=self.m_apply, height=28, width=90,
                corner_radius=8, font=T.s_Font(12, True), fg_color=T.ACCENT,
                hover_color=T.ACCENT_LIGHT,
            )
            self.m_apply_button.grid(row=0, column=2, padx=(0, 10))
            self.m_bar.grid_remove()
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_show_bar(self, busy: bool, rows: list[dict[str, dict[str, Any]]]) -> bool:
        """Show whether the trainings use the evaluation that is set."""
        try:
            special = self.__m_special
            if special is None:
                return False
            change, draft = EvaluationChange(special.m_root), bool(self.__m_panel().m_draft)
            asked = busy and change.m_asked()
            old = busy and not asked and not draft and any(
                change.m_is_old(row["home"]) for steps in rows for row in steps.values()
                if row["state"] in SpecialistRound.AT_WORK
            )
            if not (asked or draft or old):
                self.m_bar.grid_remove()
                return False
            self.m_bar_text.configure(
                text=self.JUDGING if asked else self.DRAFT if draft else self.OLD)
            for button, wanted in ((self.m_discard, draft and not asked),
                                   (self.m_apply_button, not asked)):
                (button.grid if wanted else button.grid_remove)()
            self.m_bar.grid()
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_panel(self) -> RatingPanel:
        """Return the panel in which the evaluation is set."""
        try:
            return self.m_pages[self.GENERAL].m_rating
        except Exception:
            raise
        finally:
            pass

    def m_judge_again(self) -> bool:
        """Use the stored evaluation for the trainings that run and the kept networks."""
        try:
            if self.__m_special is None:
                return False
            special, busy = self.__m_special, self.__m_special.m_is_active()
            change = EvaluationChange(special.m_root)
            count = change.m_apply(special.m_folder(), busy)
            if busy:  # at once, also when the round's process began with an earlier version
                rows = [row for steps in special.m_rows() for row in steps.values()]
                for name in change.m_old(str(row["home"].m_path) for row in rows
                                         if row["state"] in special.AT_WORK):
                    ProcessEnd.s_Tell(
                        Path(name), EvolutionRunFolder.STOP, "the evaluation was changed")
            if not busy:
                self.m_say("The kept networks were judged again"
                           + (f": {count} sounds have another best one." if count else "."))
            return True
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.m_say(str(exc))
            return False
        finally:
            pass

    def m_apply(self) -> bool:
        """The button: confirm the changed evaluation."""
        try:
            done = self.__m_panel().m_apply()
            self.m_refresh()
            return done
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.m_say(f"This cannot be stored: {exc}")
            return False
        finally:
            pass

    def m_forget(self) -> bool:
        """The button: take the changes of the evaluation back."""
        try:
            done = self.__m_panel().m_discard()
            self.m_refresh()
            return done
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_is_open(self) -> bool:
        """Before a start: True, and a message, while a changed evaluation is not confirmed."""
        try:
            if not self.__m_panel().m_draft:
                return False
            return self.m_say(self.FIRST)
        except Exception:
            raise
        finally:
            pass

    def m_show_tab(self, name: str) -> bool:
        """Bring one page to the front."""
        try:
            for title, page in self.m_pages.items():
                if title == name:
                    page.m_frame.grid(row=0, column=0, sticky="nsew")
                else:
                    page.m_frame.grid_forget()
            AppLog.s_Debug("page", name=name)
            self.__m_shown = name
            self.__m_tabs.set(name)
            self.__m_memory.m_set(self.TAB, name)
            return self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_tick(self) -> bool:
        """Refresh now and plan the next refresh."""
        try:
            return self.m_refresh()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            self.m_window.after(self.REFRESH_MS, self.__m_tick)

    def m_refresh(self) -> bool:
        """Show the newest state in the header and on the page in front."""
        try:
            if self.__m_special is None:
                return False
            busy = self.__m_special.m_is_active()
            goes_on, begun = self.m_pages[self.STAGES].m_state()
            self.m_go.configure(
                text=self.STOP if busy else self.GO_ON if goes_on else self.START,
                fg_color=T.RAISED if busy else T.ACCENT,
                hover_color=T.BORDER if busy else T.ACCENT_LIGHT,
            )
            if begun and not busy:
                self.m_anew.grid()
            else:
                self.m_anew.grid_remove()
            if FreshStart(self.__m_special).m_is_possible():
                self.m_over.grid()
            else:
                self.m_over.grid_remove()
            if busy:
                self.m_pause.grid()
                (self.m_pause.select if StagePause(self.__m_special.m_root).m_asked()
                 else self.m_pause.deselect)()
            else:
                self.m_pause.grid_remove()
            rows = self.__m_special.m_rows()
            self.__m_tell(busy, rows)
            self.m_activity.m_show(self.m_pages[self.MODELS].m_column, rows, busy)
            self.__m_show_bar(busy, rows)
            self.m_undo.m_look()
            return bool(self.m_pages[self.__m_shown].m_refresh())
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.m_say(f"Could not read the trainings: {exc}")
            return False
        finally:
            pass

    def __m_tell(self, busy: bool, rows: list[dict[str, dict[str, Any]]]) -> bool:
        """Say in the header what trains."""
        try:
            if self.__m_special is None:
                return False
            paused = StagePause(self.__m_special.m_root).m_paused()
            at_work = [
                (stage, row) for stage, steps in enumerate(rows, 1) for row in steps.values()
                if row["state"] in SpecialistRound.AT_WORK
            ]
            if at_work and busy:
                names = ", ".join(row["name"].split(",")[0] for _, row in at_work)
                text, colour = f"Stage {at_work[0][0]} of {len(rows)} trains: {names}", T.CYAN
            elif paused and not busy:
                text, colour = f"Paused after stage {paused}. 'Go on' begins the next", T.TEXT
            else:
                text, colour = ("The next training begins", T.CYAN) if busy else ("", T.MUTED)
            self.__m_state.configure(text=text, text_color=colour)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_say(self, text: str) -> bool:
        """Show a line at the bottom of the window for a while."""
        try:
            AppLog.s_Info("message", text=text)
            self.m_status.configure(text=text)
            if self.__m_fading:
                self.m_window.after_cancel(self.__m_fading)
            self.__m_fading = self.m_window.after(
                self.MESSAGE_MS, lambda: self.m_status.configure(text="")
            )
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_press(self) -> bool:
        """The button: start, go on or stop, whichever it says."""
        try:
            if self.__m_special is None:
                return False
            if self.__m_special.m_is_active():
                self.m_say("Stopped. 'Go on' continues from the last complete generation.")
                return self.__m_special.m_stop()
            if self.__m_is_open():
                return False
            done = self.m_pages[self.STAGES].m_start()
            self.m_refresh()
            return bool(done)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_change_pause(self) -> bool:
        """The switch: stop by itself when the stage that trains now is over, or not."""
        try:
            progress = self.__m_special.m_progress() if self.__m_special else None
            if self.__m_special is None or progress is None:
                return False
            wanted = bool(self.m_pause.get())
            self.m_say("The program stops when every network is done with this stage. 'Go on' "
                       "begins the next one." if wanted else "The next stage begins by itself.")
            StagePause(self.__m_special.m_root).m_ask(progress.m_stage if wanted else 0)
            return self.m_undo.m_look(True)
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.m_say(f"This cannot be stored: {exc}")
            return False
        finally:
            pass

    def m_begin(self) -> bool:
        """Play the program from its first stage; its networks so far are kept."""
        try:
            if self.__m_is_open():
                return False
            done = self.m_pages[self.STAGES].m_start(True)
            self.m_refresh()
            return bool(done)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_calm(self) -> bool:
        """Forget the first press of Start over."""
        try:
            if self.__m_doubt:
                self.m_window.after_cancel(self.__m_doubt)
            self.__m_doubt = ""
            self.m_over.configure(text=self.OVER, fg_color=T.RAISED, hover_color=T.BORDER)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_start_over(self) -> bool:
        """Put all models away, after asking once more. Nothing begins to train."""
        try:
            if not self.__m_doubt:
                self.m_over.configure(text=self.SURE, fg_color=T.DANGER, hover_color=T.WARNING)
                self.m_say("Press again: all models so far go to the legacy models. They are not "
                           "shown any more and nothing breeds from them. Your settings stay, "
                           "and nothing trains until you press Start training.")
                self.__m_doubt = self.m_window.after(self.SURE_MS, self.__m_calm)
                return False
            self.__m_calm()
            problem = "no runs" if self.__m_special is None else (
                FreshStart(self.__m_special).m_reset())
            self.m_say(problem or "All models are put away. Set what you like, then press Start "
                                  "training: it begins with new networks.")
            self.m_refresh()
            return not problem
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
