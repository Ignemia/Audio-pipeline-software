"""One run in the list of a method: name, state, progress and score."""

from collections.abc import Callable
from typing import Any

from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class RunCard:
    """A clickable card that is updated in place."""

    def __init__(self, parent: Any, on_click: Callable[[], Any]) -> None:
        """Build the card's labels."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.m_frame: Any = ui.CTkFrame(
                parent, fg_color=T.PANEL, border_width=1, border_color=T.BORDER, corner_radius=10
            )
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.__m_name: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(13, True), text_color=T.TEXT, anchor="w"
            )
            self.__m_score: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(13, True), text_color=T.TEXT, anchor="e"
            )
            self.__m_state: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), anchor="w", height=16
            )
            self.__m_at: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), text_color=T.MUTED, anchor="e", height=16
            )
            self.__m_left: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), text_color=T.TEXT, anchor="w", height=16
            )
            self.__m_size: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), text_color=T.MUTED, anchor="w", height=16
            )
            self.__m_ended: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(11), text_color=T.WARNING, anchor="w",
                justify="left", wraplength=215,
            )
            self.__m_bar: Any = ui.CTkProgressBar(self.m_frame, height=5, fg_color=T.RAISED)
            self.__m_name.grid(row=0, column=0, sticky="w", padx=(12, 4), pady=(8, 0))
            self.__m_score.grid(row=0, column=1, sticky="e", padx=(4, 12), pady=(8, 0))
            self.__m_state.grid(row=1, column=0, sticky="w", padx=(12, 4))
            self.__m_at.grid(row=1, column=1, sticky="e", padx=(4, 12))
            self.__m_left.grid(row=2, column=0, columnspan=2, sticky="w", padx=12)
            self.__m_size.grid(row=3, column=0, columnspan=2, sticky="w", padx=12)
            self.__m_ended.grid(row=4, column=0, columnspan=2, sticky="w", padx=12)
            self.__m_bar.grid(row=5, column=0, columnspan=2, sticky="ew", padx=12, pady=(5, 10))
            for widget in (
                self.m_frame, self.__m_name, self.__m_score, self.__m_state, self.__m_at,
                self.__m_size, self.__m_ended, self.__m_left,
            ):
                widget.bind("<Button-1>", lambda _: on_click())
                widget.configure(cursor="hand2")
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize RunCard: {exc}") from exc
        finally:
            pass

    def m_show(self, row: dict[str, Any], picked: bool) -> bool:
        """Update every value."""
        try:
            title, colour = T.STATES.get(row["state"], T.STATES["failed"])
            if row["status"].get("kind") == "guided":
                title += "  \u00b7  edited"
            self.__m_name.configure(text=row["name"])
            best = row["rating"] if row["rating"] is not None else row["auc"]
            score = "" if best is None else f"{100 * best:.1f}"
            self.__m_score.configure(text=score)
            self.__m_state.configure(text=title, text_color=colour)
            self.__m_at.configure(text=row["at"])
            left = row.get("left", "")
            self.__m_left.configure(
                text=left, text_color=T.TEXT if row["state"] == "running" else T.MUTED
            )
            size = row.get("size")
            self.__m_size.configure(
                text=f"{size['neurons']:,} neurons \u00b7 {size['links']:,} connections"
                if size else ""
            )
            bad = row["state"] in ("interrupted", "failed")
            self.__m_ended.configure(
                text=row.get("ended", ""), text_color=T.WARNING if bad else T.MUTED
            )
            for label, shown in (
                (self.__m_left, left), (self.__m_size, size), (self.__m_ended, row.get("ended")),
            ):
                if shown:
                    label.grid()
                else:
                    label.grid_remove()
            self.__m_bar.configure(progress_color=colour)
            self.__m_bar.set(row["progress"])
            self.m_frame.configure(
                border_color=T.ACCENT if picked else T.BORDER,
                fg_color=T.RAISED if picked else T.PANEL,
            )
            return True
        except Exception:
            return False
        finally:
            pass
