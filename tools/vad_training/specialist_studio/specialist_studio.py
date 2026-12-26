"""The application for networks that know one sound each, and for the one they become."""

import sys
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.general_page import GeneralPage
from tools.vad_training.legacy_models import LegacyModels
from tools.vad_training.models_page import ModelsPage
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.quiet_window import QuietWindow
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.stage_pause import StagePause
from tools.vad_training.stages_page import StagesPage
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.window_memory import WindowMemory


class SpecialistStudio:
    """Three pages; training starts by its button only and goes on when the window is closed."""

    REFRESH_MS: int = 1500
    MESSAGE_MS: int = 12_000
    TITLE: str = "Voice specialists"
    STAGES: str = "Settings"
    MODELS: str = "Models"
    GENERAL: str = "General and data"
    START: str = "Start training"
    GO_ON: str = "Go on"
    STOP: str = "Stop training"
    AGAIN: str = "Repeat with the best"
    OVER: str = "Start over"
    SURE: str = "Really start over?"
    SURE_MS: int = 8000  # to press again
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
            window = ui.CTk(fg_color=T.APP)
            QuietWindow.s_Calm(window)
            window.title(self.TITLE)
            window.geometry("{}x{}".format(*self.SIZE))
            window.minsize(*self.LEAST)
            icon = Path(__file__).with_name("icon.ico")
            if icon.is_file() and sys.platform == "win32":
                window.iconbitmap(str(icon))
            window.grid_columnconfigure(0, weight=1)
            window.grid_rowconfigure(1, weight=1)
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
            print(f"the specialists' window failed: {exc}")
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
            head.grid_columnconfigure(2, weight=1)
            ui.CTkLabel(head, text=self.TITLE, font=T.s_Font(20, True), text_color=T.TEXT).grid(
                row=0, column=0, padx=(2, 26)
            )
            self.__m_tabs: Any = ui.CTkSegmentedButton(
                head, values=[self.STAGES, self.MODELS, self.GENERAL], command=self.m_show_tab,
                height=34, font=T.s_Font(13), fg_color=T.PANEL, selected_color=T.ACCENT,
                corner_radius=8, selected_hover_color=T.ACCENT_LIGHT, unselected_color=T.PANEL,
                unselected_hover_color=T.RAISED, text_color=T.TEXT,
            )
            self.__m_tabs.grid(row=0, column=1, sticky="w")
            self.__m_state: Any = ui.CTkLabel(
                head, text="", font=T.s_Font(12), text_color=T.MUTED, anchor="e"
            )
            self.__m_state.grid(row=0, column=2, sticky="ew", padx=14)
            self.m_anew: Any = ui.CTkButton(
                head, text=self.AGAIN, command=self.m_begin, height=34, width=140,
                corner_radius=8, font=T.s_Font(12), fg_color=T.RAISED, hover_color=T.BORDER,
            )
            self.m_anew.grid(row=0, column=3, padx=(0, 10))
            self.m_pause: Any = ui.CTkSwitch(
                head, text=self.PAUSE, command=self.m_change_pause, font=T.s_Font(12),
                progress_color=T.ACCENT, text_color=T.TEXT,
            )
            self.m_pause.grid(row=0, column=3, padx=(0, 14))
            self.m_over: Any = ui.CTkButton(
                head, text=self.OVER, command=self.m_start_over, height=34, width=100,
                corner_radius=8, font=T.s_Font(12), fg_color=T.RAISED, hover_color=T.BORDER,
            )
            self.m_over.grid(row=0, column=4, padx=(0, 10))
            self.m_go: Any = ui.CTkButton(
                head, text=self.START, command=self.m_press, height=34, width=130,
                corner_radius=8, font=T.s_Font(13, True), fg_color=T.ACCENT,
                hover_color=T.ACCENT_LIGHT,
            )
            self.m_go.grid(row=0, column=5)
            body = ui.CTkFrame(window, fg_color="transparent")
            body.grid(row=1, column=0, sticky="nsew", padx=20)
            body.grid_columnconfigure(0, weight=1)
            body.grid_rowconfigure(0, weight=1)
            self.m_pages = {
                self.STAGES: StagesPage(body, special, self.m_say, self.__m_memory),
                self.MODELS: ModelsPage(body, store, special, scale),
                self.GENERAL: GeneralPage(body, special.m_root, data_dir, self.m_say),
            }
            self.m_status: Any = ui.CTkLabel(
                window, text="", font=T.s_Font(11), text_color=T.MUTED, anchor="w"
            )
            self.m_status.grid(row=2, column=0, sticky="ew", padx=24, pady=(6, 8))
            return True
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
            self.__m_shown = name
            self.__m_tabs.set(name)
            self.__m_memory.m_set(self.TAB, name)
            return self.m_refresh()
        except Exception:
            return False
        finally:
            pass

    def __m_tick(self) -> bool:
        """Refresh now and plan the next refresh."""
        try:
            return self.m_refresh()
        except Exception:
            return False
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
            if not busy and LegacyModels(self.__m_special.m_root).m_shown():
                self.m_over.grid()
            else:
                self.m_over.grid_remove()
            if busy:
                self.m_pause.grid()
                (self.m_pause.select if StagePause(self.__m_special.m_root).m_asked()
                 else self.m_pause.deselect)()
            else:
                self.m_pause.grid_remove()
            self.__m_tell(busy)
            return bool(self.m_pages[self.__m_shown].m_refresh())
        except Exception as exc:
            self.m_say(f"Could not read the trainings: {exc}")
            return False
        finally:
            pass

    def __m_tell(self, busy: bool) -> bool:
        """Say in the header what trains."""
        try:
            if self.__m_special is None:
                return False
            rows = self.__m_special.m_rows()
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
        except Exception:
            return False
        finally:
            pass

    def m_say(self, text: str) -> bool:
        """Show a line at the bottom of the window for a while."""
        try:
            self.m_status.configure(text=text)
            if self.__m_fading:
                self.m_window.after_cancel(self.__m_fading)
            self.__m_fading = self.m_window.after(
                self.MESSAGE_MS, lambda: self.m_status.configure(text="")
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_press(self) -> bool:
        """The button: start, go on or stop, whichever it says."""
        try:
            if self.__m_special is None:
                return False
            if self.__m_special.m_is_active():
                self.m_say("Every training saves itself, then stops. 'Go on' continues.")
                return self.__m_special.m_stop()
            done = self.m_pages[self.STAGES].m_start()
            self.m_refresh()
            return bool(done)
        except Exception:
            return False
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
            return StagePause(self.__m_special.m_root).m_ask(progress.m_stage if wanted else 0)
        except Exception as exc:
            self.m_say(f"This cannot be stored: {exc}")
            return False
        finally:
            pass

    def m_begin(self) -> bool:
        """Play the program from its first stage; its networks so far are kept."""
        try:
            done = self.m_pages[self.STAGES].m_start(True)
            self.m_refresh()
            return bool(done)
        except Exception:
            return False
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
        except Exception:
            return False
        finally:
            pass

    def m_start_over(self) -> bool:
        """Put all models away and train the program shown from nothing; it asks once more."""
        try:
            if not self.__m_doubt:
                self.m_over.configure(text=self.SURE, fg_color=T.DANGER, hover_color=T.WARNING)
                self.m_say("Press again: all models so far go to the legacy models. They are not "
                           "shown any more, nothing breeds from them, and training begins with "
                           "new networks. Your settings stay.")
                self.__m_doubt = self.m_window.after(self.SURE_MS, self.__m_calm)
                return False
            self.__m_calm()
            done = self.m_pages[self.STAGES].m_start(True, True)
            self.m_refresh()
            return bool(done)
        except Exception:
            return False
        finally:
            pass
