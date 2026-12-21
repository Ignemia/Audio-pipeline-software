"""One method's tab: its runs, and the front runner of the best or the clicked one."""

import tkinter as tk
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.network_canvas import NetworkCanvas


class EvolutionOverviewTab:
    """Run list above, network below. Without a click the run with the best AUC is shown."""

    ROW: int = 24
    COLOURS: dict[str, str] = {
        "running": "#2f81f7",
        "done": "#2da44e",
        "waiting": "#8b949e",
        "unreadable": "#cf222e",
    }

    def __init__(self, parent: Any, store: EvolutionRunStore, phases: tuple[str, ...]) -> None:
        """Build the widgets for the named phases (empty: every phase)."""
        try:
            self.__m_store: EvolutionRunStore = store
            self.__m_phases: tuple[str, ...] = phases
            self.__m_picked: str = ""
            self.__m_rows: list[dict[str, Any]] = []
            self.m_frame: Any = tk.Frame(parent, bg="#0d1117")
            self.__m_list: Any = None
            if phases:
                self.__m_list = tk.Canvas(
                    self.m_frame, bg="#0d1117", height=self.ROW * 8 + 8, highlightthickness=0
                )
                self.__m_list.pack(side="top", fill="x")
                self.__m_list.bind("<Button-1>", self.__m_pick)
            drawing = tk.Canvas(self.m_frame, bg="#010409", highlightthickness=0)
            drawing.pack(side="top", fill="both", expand=True)
            self.__m_network: NetworkCanvas = NetworkCanvas(drawing)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize EvolutionOverviewTab: {exc}") from exc
        finally:
            pass

    def m_refresh(self) -> bool:
        """Read the runs again and redraw the list and the network."""
        try:
            self.__m_rows = [
                row
                for name, rows in self.__m_store.m_read_phases()
                if not self.__m_phases or name in self.__m_phases
                for row in rows
            ]
            self.__m_rows.sort(key=lambda row: -(row["auc"] or 0.0))
            shown = next((r for r in self.__m_rows if r["name"] == self.__m_picked), None)
            if shown is None:
                shown = next((r for r in self.__m_rows if r["auc"] is not None), None)
            self.__m_draw_list(shown)
            model = self.__m_store.m_read_model(Path(shown["folder"])) if shown else None
            title = ""
            if shown is not None:
                title = f"{shown['name']}   {shown['at']}"
                if shown["auc"] is not None:
                    title += f"   speech ranking {shown['auc']:.3f} (1.0 is perfect)"
            self.__m_network.m_show(model, title)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_draw_list(self, shown: dict[str, Any] | None) -> bool:
        """Draw the runs, best first; the one in the drawing is marked."""
        try:
            canvas = self.__m_list
            if canvas is None:
                return False
            canvas.delete("all")
            for index, row in enumerate(self.__m_rows):
                y = 4 + index * self.ROW
                colour = self.COLOURS.get(row["state"], "#8b949e")
                if row is shown:
                    canvas.create_rectangle(8, y, 960, y + self.ROW, fill="#161b22", outline="")
                score = "" if row["auc"] is None else f"auc {row['auc']:.3f}"
                if row["best"] is not None:
                    score += f"   loss {row['best']:.3f}"
                for x, text, shade in (
                    (16, row["name"], "#c9d1d9"), (235, row["at"], colour),
                    (660, score, "#c9d1d9"),
                ):
                    canvas.create_text(
                        x, y + 12, anchor="w", text=text, fill=shade, font=("Segoe UI", 10)
                    )
                canvas.create_rectangle(340, y + 6, 640, y + 18, fill="#21262d", outline="")
                right = 340 + int(300 * row["progress"])
                canvas.create_rectangle(340, y + 6, right, y + 18, fill=colour, outline="")
            canvas.configure(scrollregion=(0, 0, 980, 8 + len(self.__m_rows) * self.ROW))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_pick(self, event: Any) -> bool:
        """Show the clicked run's network."""
        try:
            index = int((self.__m_list.canvasy(event.y) - 4) // self.ROW)
            if 0 <= index < len(self.__m_rows):
                self.__m_picked = self.__m_rows[index]["name"]
                self.m_refresh()
                return True
            return False
        except Exception:
            return False
        finally:
            pass
