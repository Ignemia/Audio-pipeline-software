"""Colours, fonts and table style of the window: the same tokens as the web app."""

from tkinter import ttk
from typing import Any

from tools.app_log import AppLog


class MonitorTheme:
    """One place for how the window looks (values from frontend/shared tokens.styl)."""

    CANVAS: str = "#06080d"
    APP: str = "#0e1117"
    PANEL: str = "#161b24"
    RAISED: str = "#1f2533"
    BORDER: str = "#262c3b"
    TEXT: str = "#e2e8f0"
    MUTED: str = "#8a96a8"
    DIM: str = "#546074"
    ACCENT: str = "#5e72e4"
    ACCENT_LIGHT: str = "#7789f2"
    CYAN: str = "#38bdf8"
    SUCCESS: str = "#2dce89"
    WARNING: str = "#fb6340"
    DANGER: str = "#f5365c"
    FONT: str = "Segoe UI"
    METHODS: dict[str, tuple[str, str]] = {  # by TrainingMethod
        "neat": ("NEAT", "#f0a030"),
        "hybrid": ("HYBRID", "#7789f2"),
        "gru": ("GRU", "#2dce89"),
        "join": ("Join only", "#e2e8f0"),
    }
    STATES: dict[str, tuple[str, str]] = {
        "waiting": ("Waiting", "#546074"),
        "running": ("Training", "#38bdf8"),
        "paused": ("Paused", "#fbbf24"),
        "stopped": ("Stopped", "#fbbf24"),
        "interrupted": ("Interrupted", "#fb6340"),
        "again": ("Trains again", "#fbbf24"),
        "failed": ("Failed", "#f5365c"),
        "finished": ("Finished", "#2dce89"),
    }

    @staticmethod
    def s_Font(size: int = 13, bold: bool = False) -> tuple[str, int, str]:
        """Return a font for customtkinter widgets."""
        try:
            return (MonitorTheme.FONT, size, "bold" if bold else "normal")
        except Exception as exc:
            return AppLog.s_Handled(exc, ("Segoe UI", 13, "normal"))
        finally:
            pass

    @staticmethod
    def s_StyleTables(window: Any, scale: float) -> bool:
        """Give ttk tables the look of the rest of the window."""
        try:
            style = ttk.Style(window)
            style.theme_use("clam")
            style.configure(
                "Monitor.Treeview", background=MonitorTheme.PANEL, foreground=MonitorTheme.TEXT,
                fieldbackground=MonitorTheme.PANEL, borderwidth=0, rowheight=int(26 * scale),
                font=(MonitorTheme.FONT, -int(12 * scale)),
            )
            style.configure(
                "Monitor.Treeview.Heading", background=MonitorTheme.PANEL,
                foreground=MonitorTheme.MUTED, borderwidth=0, relief="flat",
                font=(MonitorTheme.FONT, -int(11 * scale)),
            )
            style.map("Monitor.Treeview.Heading", background=[("active", MonitorTheme.PANEL)])
            style.map(
                "Monitor.Treeview", background=[("selected", MonitorTheme.ACCENT)],
                foreground=[("selected", "#ffffff")],
            )
            style.layout("Monitor.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
