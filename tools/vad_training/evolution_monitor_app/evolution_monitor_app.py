"""The training window (tkinter). The trainers run on their own; closing it never stops them."""

import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

from tools.vad_training.automatic_view import AutomaticView
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.design_store import DesignStore
from tools.vad_training.evolution_home_tab import EvolutionHomeTab
from tools.vad_training.evolution_overview_tab import EvolutionOverviewTab
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_design_tab import NetworkDesignTab
from tools.vad_training.network_trial import NetworkTrial
from tools.vad_training.pretrain_job import PretrainJob
from tools.vad_training.quiet_window import QuietWindow
from tools.vad_training.rating_tab import RatingTab
from tools.vad_training.rounds_tab import RoundsTab
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.window_memory import WindowMemory


class EvolutionMonitorApp:
    """Overview, one tab per method, and the workspace for networks edited by hand."""

    REFRESH_MS: int = 1500
    MESSAGE_MS: int = 12_000
    TITLE: str = "Voice network training"
    HOME: str = "Overview"
    DESIGN: str = "Design"
    RATING: str = "Rating"
    ROUNDS: str = "Rounds"
    KINDS: tuple[str, ...] = ("neat", "gru", "hybrid")
    HINT: str = "Finish by: 10:45 stops at that time \u00b7 -8:00 trains for 8 hours"

    def __init__(self) -> None:
        """Nothing is opened until m_run."""
        try:
            self.m_window: Any = None
            self.__m_store: EvolutionRunStore | None = None
            self.__m_queue: TrainingRunQueue | None = None
            self.__m_home: EvolutionHomeTab | None = None
            self.__m_design: NetworkDesignTab | None = None
            self.__m_rating: RatingTab | None = None
            self.__m_rounds: RoundsTab | None = None
            self.__m_auto: AutomaticView | None = None
            self.__m_methods: dict[str, EvolutionOverviewTab] = {}
            self.__m_phases: list[tuple[str, list[dict[str, Any]]]] = []
            self.__m_gpu: tuple[str, str] = ("\u2013", "")
            self.__m_asking: threading.Thread | None = None
            self.__m_shown: str = self.HOME
            self.__m_fading: str = ""
            self.__m_memory: WindowMemory = WindowMemory(Path("."))
        except Exception as exc:
            raise RuntimeError("Failed to initialize EvolutionMonitorApp") from exc
        finally:
            pass

    def m_run(self, run_folder: str, data_dir: str, close_after_ms: int = 0) -> int:
        """Show the runs under run_folder until the window is closed; returns the exit code."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            ui.set_appearance_mode("dark")
            root = Path(run_folder)
            root.mkdir(parents=True, exist_ok=True)
            self.__m_store = EvolutionRunStore(root)
            self.__m_memory = WindowMemory(root)
            self.__m_queue = TrainingRunQueue(self.__m_store, Path(data_dir))
            QuietWindow.s_Hold()
            window = ui.CTk(fg_color=T.APP)
            QuietWindow.s_Calm(window)
            window.title(self.TITLE)
            window.geometry("1440x880")
            window.minsize(1240, 740)
            icon = Path(__file__).with_name("icon.ico")
            if icon.is_file() and sys.platform == "win32":
                window.iconbitmap(str(icon))
            window.grid_columnconfigure(0, weight=1)
            window.grid_rowconfigure(1, weight=1)
            self.m_window = window
            scale = float(ui.ScalingTracker.get_window_scaling(window))
            T.s_StyleTables(window, scale)
            self.__m_build(ui, window, scale, Path(data_dir))
            last = str(self.__m_memory.m_get("tab", self.HOME))
            self.m_show_tab(last if last in self.__m_pages() else self.HOME)
            self.__m_tick()
            if close_after_ms:
                window.after(close_after_ms, window.destroy)
            window.mainloop()
            return 0
        except Exception as exc:
            print(f"training window failed: {exc}")
            return 1
        finally:
            pass

    def __m_build(self, ui: Any, window: Any, scale: float, data_dir: Path) -> bool:
        """Header with tabs and training buttons, pages below."""
        try:
            memory = self.__m_memory
            store, plan = self.__m_store, [
                phase["name"] for phase in self.__m_plan() if not phase.get("round")
            ]
            head = ui.CTkFrame(window, fg_color="transparent")
            head.grid(row=0, column=0, sticky="ew", padx=20, pady=(14, 12))
            head.grid_columnconfigure(1, weight=1)
            ui.CTkLabel(
                head, text=self.TITLE, font=T.s_Font(20, True), text_color=T.TEXT
            ).grid(row=0, column=0, padx=(2, 26))
            self.__m_tabs: Any = ui.CTkSegmentedButton(
                head, values=[self.HOME, *plan, self.ROUNDS, self.DESIGN, self.RATING],
                command=self.m_show_tab,
                height=34,
                font=T.s_Font(13), fg_color=T.PANEL, selected_color=T.ACCENT, corner_radius=8,
                selected_hover_color=T.ACCENT_LIGHT, unselected_color=T.PANEL,
                unselected_hover_color=T.RAISED, text_color=T.TEXT,
            )
            self.__m_tabs.grid(row=0, column=1, sticky="w")
            bar = ui.CTkFrame(head, fg_color="transparent")
            bar.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(12, 0))
            bar.grid_columnconfigure(1, weight=1)
            box = ui.CTkFrame(bar, fg_color="transparent")
            box.grid(row=0, column=0, padx=(2, 0))
            ui.CTkLabel(
                box, text="Runners", font=T.s_Font(12), text_color=T.MUTED
            ).pack(side="left", padx=(0, 8))
            self.__m_slots: dict[str, Any] = {}
            for kind in self.KINDS:
                ui.CTkLabel(
                    box, text=kind.upper(), font=T.s_Font(11), text_color=T.MUTED
                ).pack(side="left", padx=(0, 4))
                menu = ui.CTkOptionMenu(
                    box, values=[str(count) for count in range(7)], width=48, height=30,
                    fg_color=T.PANEL, button_color=T.PANEL, button_hover_color=T.ACCENT,
                    font=T.s_Font(13), dropdown_fg_color=T.RAISED,
                )
                menu.set(str(memory.m_get(f"runners_{kind}", 2)))
                menu.configure(command=lambda _: self.__m_remember())
                menu.pack(side="left", padx=(0, 6))
                self.__m_slots[kind] = menu
            self.__m_go: Any = ui.CTkButton(
                head, text="Start training", command=self.__m_press_go, height=34, width=126,
                corner_radius=8, font=T.s_Font(13, True), fg_color=T.ACCENT,
                hover_color=T.ACCENT_LIGHT,
            )
            self.__m_go.grid(row=0, column=2)
            ui.CTkLabel(
                bar, text="Finish by", font=T.s_Font(12), text_color=T.MUTED
            ).grid(row=0, column=2, padx=(6, 8))
            self.__m_until: Any = ui.CTkEntry(
                bar, width=78, height=30, placeholder_text="no limit", font=T.s_Font(13),
                fg_color=T.PANEL, border_color=T.BORDER, justify="center",
            )
            self.__m_until.grid(row=0, column=3, padx=(0, 6))
            self.__m_until.bind("<Return>", lambda _: self.__m_press_apply())
            self.__m_apply: Any = ui.CTkButton(
                bar, text="Apply", command=self.__m_press_apply, width=58, height=30,
                corner_radius=8, font=T.s_Font(12), fg_color=T.RAISED, hover_color=T.BORDER,
            )
            self.__m_apply.grid(row=0, column=4)
            self.__m_until.bind("<KeyRelease>", lambda _: self.__m_explain())
            self.__m_until.bind("<KeyRelease>", lambda _: self.__m_remember(), add="+")
            if memory.m_get("finish_by"):
                self.__m_until.insert(0, memory.m_get("finish_by"))
            self.__m_hint: Any = ui.CTkLabel(
                bar, text=self.HINT, font=T.s_Font(11), text_color=T.MUTED
            )
            self.__m_hint.grid(row=0, column=1, sticky="e", padx=(12, 12))
            body = ui.CTkFrame(window, fg_color="transparent")
            body.grid(row=1, column=0, sticky="nsew", padx=20)
            body.grid_columnconfigure(0, weight=1)
            body.grid_rowconfigure(0, weight=1)
            if store is None:
                raise RuntimeError("no runs folder")
            self.__m_home = EvolutionHomeTab(body, store, scale, self.__m_edit, self.__m_say)
            for name in plan:
                self.__m_methods[name] = EvolutionOverviewTab(
                    body, store, name, scale, self.__m_edit, self.__m_start_one, self.__m_say,
                    memory,
                )
            self.__m_design = NetworkDesignTab(
                body, NetworkTrial(data_dir), scale, DesignStore(store.m_root),
                PretrainJob(store.m_root, Path(data_dir)),
            )
            self.__m_rounds = RoundsTab(
                body, store, scale, self.__m_edit, self.__m_start_one, self.__m_say, memory
            )
            self.__m_rating = RatingTab(body, store, self.__m_say, memory)
            self.__m_auto = AutomaticView(
                head, memory, self.__m_tabs, self.__m_methods, self.m_show_tab
            )
            self.__m_auto.m_button.grid(row=0, column=1, sticky="e", padx=(0, 12))
            self.__m_status: Any = ui.CTkLabel(
                window, text="", font=T.s_Font(11), text_color=T.MUTED, anchor="w"
            )
            self.__m_status.grid(row=2, column=0, sticky="ew", padx=24, pady=(6, 8))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_plan(self) -> list[dict[str, Any]]:
        """Return the planned phases."""
        try:
            return [] if self.__m_store is None else self.__m_store.m_read_plan()
        except Exception:
            return []
        finally:
            pass

    def __m_pages(self) -> dict[str, Any]:
        """Return every page's frame by tab name."""
        try:
            pages = {name: tab.m_frame for name, tab in self.__m_methods.items()}
            if self.__m_home is not None and self.__m_design is not None:
                pages[self.HOME] = self.__m_home.m_frame
                pages[self.DESIGN] = self.__m_design.m_frame
            if self.__m_rating is not None:
                pages[self.RATING] = self.__m_rating.m_frame
            if self.__m_rounds is not None:
                pages[self.ROUNDS] = self.__m_rounds.m_frame
            return pages
        except Exception:
            return {}
        finally:
            pass

    def m_show_tab(self, name: str) -> bool:
        """Bring one page to the front."""
        try:
            for title, page in self.__m_pages().items():
                if title == name:
                    page.grid(row=0, column=0, sticky="nsew")
                else:
                    page.grid_forget()
            self.__m_shown = name
            self.__m_tabs.set(name)
            self.__m_memory.m_set("tab", name)
            return self.__m_refresh()
        except Exception:
            return False
        finally:
            pass

    def __m_tick(self) -> bool:
        """Refresh now and plan the next refresh."""
        try:
            if self.__m_asking is None or not self.__m_asking.is_alive():
                self.__m_asking = threading.Thread(target=self.__m_read_gpu, daemon=True)
                self.__m_asking.start()
            return self.__m_refresh()
        except Exception:
            return False
        finally:
            self.m_window.after(self.REFRESH_MS, self.__m_tick)

    def __m_refresh(self) -> bool:
        """Read the runs and update the page in front."""
        try:
            if self.__m_store is None or self.__m_queue is None:
                return False
            self.__m_phases = self.__m_store.m_read_phases()
            rows = [row for _, group in self.__m_phases for row in group]
            live = any(row["state"] in ("running", "paused") for row in rows)
            busy = live or self.__m_queue.m_is_active()
            unfinished = any(row["state"] != "finished" for row in rows)
            self.__m_go.configure(
                text="Stop training" if busy else "Start training",
                fg_color=T.RAISED if busy else T.ACCENT,
                hover_color=T.BORDER if busy else T.ACCENT_LIGHT,
                state="normal" if busy or unfinished else "disabled",
            )
            self.__m_explain()
            if self.__m_auto and self.__m_auto.m_follow(self.__m_phases, self.__m_shown):
                return True
            if self.__m_shown == self.HOME and self.__m_home is not None:
                deadline = self.__m_queue.m_get_deadline()[0]
                slots = self.__m_get_slots()
                earlier = [row for _, group in self.__m_store.m_read_rounds()[1:] for row in group]
                return self.__m_home.m_refresh(
                    self.__m_phases, self.__m_gpu, slots, deadline, earlier
                )
            if self.__m_shown == self.ROUNDS and self.__m_rounds is not None:
                return self.__m_rounds.m_refresh(busy)
            if self.__m_shown == self.RATING and self.__m_rating is not None:
                named = []
                for number, (name, group) in enumerate(self.__m_store.m_read_rounds()):
                    tail = "" if number == 0 else f" \u00b7 {name}"
                    named += [{**row, "name": row["name"] + tail} for row in group]
                return self.__m_rating.m_refresh(named)
            if self.__m_design is not None:
                self.__m_design.m_refresh([r for r in rows if r["spec"].get("kind") == "neat"])
            for name, group in self.__m_phases:
                if name == self.__m_shown:
                    return self.__m_methods[name].m_refresh(group)
            return True
        except Exception as exc:
            self.__m_say(f"Could not read the runs: {exc}")
            return False
        finally:
            pass

    def __m_say(self, text: str) -> bool:
        """Show a line at the bottom of the window for a while."""
        try:
            self.__m_status.configure(text=text)
            if self.__m_fading:
                self.m_window.after_cancel(self.__m_fading)
            self.__m_fading = self.m_window.after(
                self.MESSAGE_MS, lambda: self.__m_status.configure(text="")
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_remember(self) -> bool:
        """Keep runners and finish time for the next opening."""
        try:
            for kind, count in self.__m_get_slots().items():
                self.__m_memory.m_set(f"runners_{kind}", count)
            if self.__m_queue is not None and self.__m_queue.m_is_active():
                self.__m_queue.m_change_slots(self.__m_get_slots())
            return self.__m_memory.m_set("finish_by", self.__m_until.get().strip() or None)
        except Exception:
            return False
        finally:
            pass

    def __m_get_slots(self) -> dict[str, int]:
        """Return the chosen number of runners per method."""
        try:
            return {kind: int(menu.get()) for kind, menu in self.__m_slots.items()}
        except Exception:
            return dict.fromkeys(self.KINDS, 2)
        finally:
            pass

    def __m_press_apply(self) -> bool:
        """Give the running training the finish time in the field."""
        try:
            if self.__m_queue is None:
                return False
            text = self.__m_until.get().strip()
            if not self.__m_queue.m_is_active():
                self.__m_queue.s_Deadline(text)
                return self.__m_say("The time is used when you press Start training.")
            deadline = self.__m_queue.m_change_deadline(text)
            self.__m_until.delete(0, "end")
            self.__m_remember()
            if not deadline:
                return self.__m_say("Changed: training runs until everything is done.")
            return self.__m_say(f"Changed: {self.s_Limit(deadline)}.")
        except ValueError as exc:
            return not self.__m_say(str(exc))
        finally:
            pass

    @staticmethod
    def s_Limit(limit: float) -> str:
        """Say a limit in words: a moment, or below 0 the seconds of training."""
        try:
            if limit < 0.0:
                hours = EvolutionHomeTab.s_Duration(-limit)
                return f"trains for {hours}, without the time for preparing networks"
            clock = time.strftime("%H:%M", time.localtime(limit))
            return f"stops at {clock}, {EvolutionHomeTab.s_Duration(limit - time.time())} from now"
        except Exception:
            return ""
        finally:
            pass

    def __m_explain(self) -> bool:
        """Say in words when training stops: of the working queue, or for what is typed."""
        try:
            if self.__m_queue is None:
                return False
            left = ChampionSeeder(self.__m_store).m_translating() if self.__m_store else 0.0
            if left and self.__m_queue.m_is_active():
                wait = EvolutionHomeTab.s_Duration(max(60.0, left))
                self.__m_hint.configure(
                    text=f"Preparing the best GRU for HYBRID, which starts in {wait}",
                    text_color=T.CYAN,
                )
                return True
            (deadline, done, wanted), colour = self.__m_queue.m_get_deadline(), T.CYAN
            text = "This training"
            if wanted and not self.__m_until.get().strip():
                clock = time.strftime("%H:%M", time.localtime(deadline))
                part = EvolutionHomeTab.s_Duration(done) if done >= 60.0 else "0 min"
                whole = EvolutionHomeTab.s_Duration(wanted)
                self.__m_hint.configure(
                    text=f"Trained {part} of {whole}, until about {clock}", text_color=colour
                )
                return True
            if not deadline or self.__m_until.get().strip():
                try:
                    deadline = self.__m_queue.s_Deadline(self.__m_until.get())
                except ValueError as exc:
                    self.__m_hint.configure(text=str(exc), text_color=T.WARNING)
                    return False
                busy = self.__m_queue.m_is_active()
                text = "After Apply it" if busy else "It"
                colour = T.SUCCESS
            if not deadline:
                self.__m_hint.configure(text=self.HINT, text_color=T.MUTED)
                return True
            self.__m_hint.configure(text=f"{text} {self.s_Limit(deadline)}", text_color=colour)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_press_go(self) -> bool:
        """Start everything that is open, or save and stop everything."""
        try:
            if self.__m_queue is None:
                return False
            if self.__m_go.cget("text") == "Stop training":
                self.__m_say("Every run saves itself after its current generation, then stops.")
                return self.__m_queue.m_stop_all()
            until = self.__m_until.get().strip()
            self.__m_queue.s_Deadline(until)  # refuses nonsense before anything starts
            if not self.__m_queue.m_start_queue(self.__m_get_slots(), until):
                return not self.__m_say("The last training is still ending. Try again in a minute.")
            self.__m_refresh()
            return self.__m_say(
                "Round follows round until a network is accepted or the time is up, "
                "even if you close this window."
            )
        except Exception as exc:
            return not self.__m_say(f"Could not start: {exc}")
        finally:
            pass

    def __m_start_one(self, row: dict[str, Any]) -> bool:
        """Start or continue a single run."""
        try:
            if self.__m_queue is None:
                return False
            source = row["spec"].get("source")
            if source and self.__m_store is not None:
                folder = self.__m_store.m_folder({"name": source})
                best = ChampionSeeder(self.__m_store).m_find("evolved")
                if best is None and not (folder / EvolutionRunFolder.FRONT_RUNNER).is_file():
                    return not self.__m_say("HYBRID needs a network: train NEAT or GRU first.")
            self.__m_queue.m_start_run(row)
            return self.__m_say(f"{row['name']} is starting, this takes a few seconds.")
        except Exception as exc:
            return not self.__m_say(str(exc))
        finally:
            pass

    def __m_edit(
        self, row: dict[str, Any], generation: int, genome: Any = None, origin: str = ""
    ) -> bool:
        """Open a network in the Design tab: this one, or the winner of a generation."""
        try:
            if genome is None and not origin:
                genome = EvolutionRunFolder(Path(row["folder"])).m_read_genome(generation)
                place = "the front runner" if generation < 0 else f"generation {generation:,}"
                origin = f"{place} of {row['name']}"
            if genome is None or self.__m_design is None:
                return not self.__m_say("This network was not kept.")
            self.__m_design.m_load(genome, row, origin)
            if self.__m_auto is not None:
                self.__m_auto.m_off()
            return self.m_show_tab(self.DESIGN)
        except Exception as exc:
            return not self.__m_say(f"The network could not be opened: {exc}")
        finally:
            pass

    def __m_read_gpu(self) -> bool:
        """Ask the graphics driver for load and temperature (background)."""
        try:
            query = "--query-gpu=utilization.gpu,temperature.gpu,memory.used,memory.total"
            output = subprocess.run(
                ["nvidia-smi", query, "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=3,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            ).stdout
            load, heat, used, total = (part.strip() for part in output.splitlines()[0].split(","))
            memory = f"{int(used) / 1024:.1f} of {int(total) / 1024:.0f} GB"
            self.__m_gpu = (f"{load} %", f"{round(float(heat))} \u00b0C, {memory}")
            return True
        except Exception:
            self.__m_gpu = ("none", "training uses the processor")
            return False
        finally:
            pass
