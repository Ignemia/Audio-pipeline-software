"""The switch "Pretrain first", its progress and the button that cancels it."""

from collections.abc import Callable
from typing import Any

from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.pretrain_job import PretrainJob
from tools.vad_training.torch_module_host import TorchModuleHost


class PretrainPanel:
    """Sits above the Send button; with the switch on, Send starts a pretraining instead."""

    LEAST: int = 100
    MOST: int = 200
    STANDARD: int = 150
    TITLE: str = "Pretrain first, then send the 5 best"

    def __init__(
        self, parent: Any, job: PretrainJob, on_switch: Callable[[bool], Any],
        on_show: Callable[[], Any],
    ) -> None:
        """Build the widgets; the owner places m_frame.

        on_switch hears about the switch, on_show is asked to show the networks that were found.
        """
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_job: PretrainJob = job
            self.__m_on_switch: Callable[[bool], Any] = on_switch
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            self.m_switch: Any = ui.CTkSwitch(
                self.m_frame, text=self.TITLE, font=T.s_Font(12), text_color=T.TEXT,
                progress_color=T.ACCENT, switch_height=16, switch_width=32,
                command=lambda: self.__m_on_switch(self.m_is_on()),
            )
            self.m_switch.grid(row=0, column=0, columnspan=2, sticky="w", pady=(6, 2))
            ui.CTkLabel(
                self.m_frame, text=f"Generations ({self.LEAST} to {self.MOST})", font=T.s_Font(12),
                text_color=T.MUTED, anchor="w",
            ).grid(row=1, column=0, sticky="w", pady=2)
            self.m_generations: Any = ui.CTkEntry(
                self.m_frame, height=28, width=60, font=T.s_Font(12), fg_color=T.RAISED,
                justify="right", border_color=T.BORDER,
            )
            self.m_generations.insert(0, str(self.STANDARD))
            self.m_generations.grid(row=1, column=1, sticky="e", pady=2)
            self.__m_bar: Any = ui.CTkProgressBar(
                self.m_frame, height=6, progress_color=T.ACCENT, fg_color=T.RAISED
            )
            self.__m_text: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(12), text_color=T.MUTED, justify="left",
                anchor="w", wraplength=264,
            )
            self.__m_cancel: Any = ui.CTkButton(
                self.m_frame, text="Cancel pretraining", command=job.m_cancel, height=28,
                corner_radius=8, font=T.s_Font(12), fg_color=T.RAISED, hover_color=T.BORDER,
            )
            self.m_look: Any = ui.CTkButton(
                self.m_frame, text="Show the 5 networks", command=on_show, height=28,
                corner_radius=8, font=T.s_Font(12), fg_color="transparent", border_width=1,
                border_color=T.ACCENT, hover_color=T.RAISED,
            )
            self.m_refresh()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PretrainPanel: {exc}") from exc
        finally:
            pass

    def m_is_on(self) -> bool:
        """Return whether Send should pretrain first."""
        try:
            return bool(self.m_switch.get())
        except Exception:
            return False
        finally:
            pass

    def m_start(
        self, design: dict[str, Any] | None, plan: list[tuple[dict[str, Any], ManualChildRequest]]
    ) -> str:
        """Start with the requests that Send made; returns what to tell the user."""
        try:
            text = self.m_generations.get().strip()
            if not text.isdigit() or not self.LEAST <= int(text) <= self.MOST:
                raise ValueError(f"Generations must be a number from {self.LEAST} to {self.MOST}")
            if design is None:
                raise ValueError("There is no design to pretrain.")
            self.__m_job.m_start(design, [(row["name"], order) for row, order in plan], int(text))
            self.m_refresh()
            return "Pretraining has started. The 5 best networks are sent when it is done."
        except (ValueError, OSError):
            raise
        finally:
            pass

    def m_refresh(self) -> bool:
        """Show how far the pretraining is, or how the last one ended."""
        try:
            status = self.__m_job.m_read()
            state = status.get("state")
            if state != "running":
                self.__m_bar.grid_remove()
                self.__m_cancel.grid_remove()
                tint = {"finished": T.SUCCESS, "failed": T.DANGER}.get(str(state), T.MUTED)
                self.__m_text.configure(text=status.get("text", ""), text_color=tint)
                if status.get("text"):
                    self.__m_text.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(4, 0))
                if state == "finished":
                    self.m_look.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(6, 0))
                return False
            self.m_look.grid_remove()
            done, wanted = int(status.get("generation", 0)), int(status.get("wanted", 1))
            text = f"Pretraining: generation {done} of {wanted}" if done else "Pretraining starts"
            if "error" in status:
                text += f"\nError {status['error']:.3f}, your design {status['start']:.3f}"
            self.__m_text.configure(text=text, text_color=T.CYAN)
            self.__m_bar.set(done / max(1, wanted))
            self.__m_text.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(4, 0))
            self.__m_bar.grid(row=3, column=0, columnspan=2, sticky="ew", pady=4)
            self.__m_cancel.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(2, 0))
            return True
        except Exception:
            return False
        finally:
            pass
