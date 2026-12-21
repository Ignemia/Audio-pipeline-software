"""The training progress window (tkinter). Runs apart from the trainers and only reads."""

import subprocess
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from typing import Any

from tools.vad_training.evolution_overview_tab import EvolutionOverviewTab
from tools.vad_training.evolution_run_store import EvolutionRunStore


class EvolutionMonitorApp:
    """Tabs: the best network, every run at a glance and one tab per method; self-refreshing."""

    REFRESH_MS: int = 2000
    WIDTH: int = 1120
    ROW: int = 34
    COLOURS: dict[str, str] = {
        "running": "#2f81f7",
        "done": "#2da44e",
        "waiting": "#8b949e",
        "unreadable": "#cf222e",
    }

    def __init__(self) -> None:
        """Nothing is opened until m_run."""
        try:
            self.__m_store: EvolutionRunStore | None = None
            self.__m_window: Any = None
            self.__m_canvas: Any = None
            self.__m_book: Any = None
            self.__m_tabs: dict[str, EvolutionOverviewTab] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize EvolutionMonitorApp") from exc
        finally:
            pass

    def m_run(self, run_folder: str, close_after_ms: int = 0) -> int:
        """Show the runs under run_folder until the window is closed; returns the exit code."""
        try:
            self.__m_store = EvolutionRunStore(Path(run_folder))
            window = tk.Tk()
            window.title("Formant training progress")
            window.geometry(f"{self.WIDTH}x860")
            book = ttk.Notebook(window)
            book.pack(fill="both", expand=True)
            best = EvolutionOverviewTab(book, self.__m_store, ())
            book.add(best.m_frame, text="Best network")
            listing = tk.Frame(book, bg="#0d1117")
            book.add(listing, text="All runs")
            self.__m_book, self.__m_tabs = book, {str(best.m_frame): best}
            for title, phases in self.s_Methods(self.__m_store):
                tab = EvolutionOverviewTab(book, self.__m_store, phases)
                book.add(tab.m_frame, text=title)
                self.__m_tabs[str(tab.m_frame)] = tab
            canvas = tk.Canvas(listing, bg="#0d1117", highlightthickness=0)
            bar = tk.Scrollbar(listing, orient="vertical", command=canvas.yview)
            canvas.configure(yscrollcommand=bar.set)
            bar.pack(side="right", fill="y")
            canvas.pack(side="left", fill="both", expand=True)
            canvas.bind_all(
                "<MouseWheel>", lambda event: canvas.yview_scroll(-event.delta // 120, "units")
            )
            self.__m_window, self.__m_canvas = window, canvas
            self.__m_refresh()
            if close_after_ms:
                window.after(close_after_ms, window.destroy)
            window.mainloop()
            return 0
        except Exception as exc:
            print(f"monitor failed: {exc}")
            return 1
        finally:
            pass

    def __m_refresh(self) -> bool:
        """Draw everything again and plan the next refresh."""
        try:
            canvas = self.__m_canvas
            canvas.delete("all")
            height = self.__m_draw_header()
            phases = self.__m_store.m_read_phases() if self.__m_store is not None else []
            for name, rows in phases:
                height = self.__m_draw_phase(height, name, rows)
            canvas.configure(scrollregion=(0, 0, self.WIDTH, height + 20))
            shown = self.__m_tabs.get(self.__m_book.select())
            if shown is not None:
                shown.m_refresh()
            return True
        except Exception as exc:
            self.__m_canvas.create_text(
                20, 20, anchor="w", fill="#cf222e", text=f"cannot read the runs: {exc}"
            )
            return False
        finally:
            self.__m_window.after(self.REFRESH_MS, self.__m_refresh)

    @staticmethod
    def s_Methods(store: EvolutionRunStore) -> list[tuple[str, tuple[str, ...]]]:
        """Return one tab per method: "2. Main: NEAT" and later NEAT phases share "NEAT"."""
        try:
            methods: dict[str, list[str]] = {}
            for name, _ in store.m_read_phases():
                title = name.split(":")[-1].split(",")[0].split(". ")[-1].strip()
                methods.setdefault(title, []).append(name)
            return [(title, tuple(names)) for title, names in methods.items()]
        except Exception:
            return []
        finally:
            pass

    def __m_draw_header(self) -> int:
        """Show how busy the GPU is; returns the next free height."""
        try:
            self.__m_text(20, 22, f"GPU {self.s_GpuUse()}", size=11, colour="#8b949e")
            return 44
        except Exception:
            return 44
        finally:
            pass

    def __m_draw_phase(self, top: int, name: str, rows: list[dict[str, Any]]) -> int:
        """Draw one phase heading with its runs; returns the next free height."""
        try:
            done = sum(1 for row in rows if row["state"] == "done")
            total = sum(row["progress"] for row in rows) / max(1, len(rows))
            self.__m_text(20, top + 14, name, size=13, colour="#e6edf3")
            self.__m_bar(330, top + 6, 300, total, self.COLOURS["running"])
            self.__m_text(
                645, top + 14, f"{total:.0%}  ({done} of {len(rows)} runs done)", colour="#e6edf3"
            )
            top += self.ROW
            for row in rows:
                colour = self.COLOURS.get(row["state"], "#8b949e")
                self.__m_text(40, top + 14, row["name"], colour="#c9d1d9")
                self.__m_text(235, top + 14, row["at"], colour=colour)
                self.__m_bar(330, top + 8, 300, row["progress"], colour)
                score = "" if row["best"] is None else f"loss {row['best']:.3f}"
                if row["auc"] is not None:
                    score += f"  auc {row['auc']:.3f}"
                self.__m_text(645, top + 14, score, colour="#c9d1d9")
                self.__m_curve(820, top + 4, 130, 22, row["curve"], colour)
                top += self.ROW
            return top + 12
        except Exception:
            return top + self.ROW
        finally:
            pass

    def __m_text(
        self, x: int, y: int, text: str, size: int = 10, colour: str = "#c9d1d9"
    ) -> bool:
        """Draw one line of text, left aligned."""
        try:
            self.__m_canvas.create_text(
                x, y, anchor="w", text=text, fill=colour, font=("Segoe UI", size)
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_bar(self, x: int, y: int, width: int, share: float, colour: str) -> bool:
        """Draw a progress bar."""
        try:
            canvas = self.__m_canvas
            canvas.create_rectangle(x, y, x + width, y + 14, fill="#21262d", outline="")
            canvas.create_rectangle(x, y, x + int(width * share), y + 14, fill=colour, outline="")
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_curve(
        self, x: int, y: int, width: int, height: int, values: list[float], colour: str
    ) -> bool:
        """Draw the best loss over time: falling is good."""
        try:
            if len(values) < 2:
                return False
            low, high = min(values), max(values)
            span = max(1e-9, high - low)
            points = []
            for index, value in enumerate(values):
                points.append(x + width * index / (len(values) - 1))
                points.append(y + height * (high - value) / span)
            self.__m_canvas.create_line(*points, fill=colour, width=1)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_GpuUse() -> str:
        """Return the GPU load and memory as text."""
        try:
            query = "--query-gpu=utilization.gpu,memory.used,memory.total"
            output = subprocess.run(
                ["nvidia-smi", query, "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=2,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            ).stdout
            load, used, total = (part.strip() for part in output.splitlines()[0].split(","))
            return f"{load} % busy, {int(used) / 1024:.1f} of {int(total) / 1024:.1f} GB"
        except Exception:
            return "not readable"
        finally:
            pass
