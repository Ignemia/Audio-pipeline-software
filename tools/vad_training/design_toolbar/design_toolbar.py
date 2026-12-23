"""The buttons above the drawing board, and the switch between connecting and moving."""

from collections.abc import Callable
from typing import Any

from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class DesignToolbar:
    """All buttons but the first need a network on the drawing board."""

    NEW: str = "New design"
    CONNECT: str = "Connect"
    MOVE: str = "Move"
    HELP: dict[str, str] = {
        CONNECT: "Drag from one neuron to another to connect them. Click a neuron or link to "
                 "change it. Hold Shift to move a neuron.",
        MOVE: "Drag any neuron, input or output to where you want it. It stays there and is saved "
              "with the design. Tidy up arranges everything again.",
    }

    def __init__(
        self, parent: Any, actions: dict[str, Callable[[], Any]], on_mode: Callable[[bool], Any]
    ) -> None:
        """Build one button per action; on_mode hears True when neurons are moved."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_on_mode: Callable[[bool], Any] = on_mode
            self.__m_tools: dict[str, Any] = {}
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(len(actions) + 1, weight=1)
            for column, (name, action) in enumerate(actions.items()):
                button = ui.CTkButton(
                    self.m_frame, text=name, command=action, height=32, corner_radius=8, width=20,
                    font=T.s_Font(12), fg_color=T.RAISED, hover_color=T.BORDER,
                )
                button.grid(row=0, column=column, padx=(0, 6))
                self.__m_tools[name] = button
            self.m_mode: Any = ui.CTkSegmentedButton(
                self.m_frame, values=[self.CONNECT, self.MOVE], command=self.m_set_mode,
                font=T.s_Font(12), fg_color=T.RAISED, selected_color=T.ACCENT,
                selected_hover_color=T.ACCENT_LIGHT, unselected_color=T.RAISED,
            )
            self.m_mode.set(self.CONNECT)
            self.m_mode.grid(row=0, column=len(actions), padx=(6, 0))
            self.__m_size: Any = ui.CTkLabel(
                self.m_frame, text="", font=T.s_Font(12), text_color=T.MUTED
            )
            self.__m_size.grid(row=0, column=len(actions) + 2, sticky="e")
            self.__m_help: Any = ui.CTkLabel(
                self.m_frame, text=self.HELP[self.CONNECT], font=T.s_Font(11),
                text_color=T.MUTED, anchor="w",
            )
            self.__m_help.grid(
                row=1, column=0, columnspan=len(actions) + 3, sticky="ew", pady=(4, 0)
            )
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DesignToolbar: {exc}") from exc
        finally:
            pass

    def m_set_mode(self, mode: str) -> bool:
        """Say what dragging does now."""
        try:
            self.m_mode.set(mode)
            self.__m_help.configure(text=self.HELP[mode])
            self.__m_on_mode(mode == self.MOVE)
            return mode == self.MOVE
        except Exception:
            return False
        finally:
            pass

    def m_enable(self, on: bool) -> bool:
        """Switch the buttons that need a network."""
        try:
            for name, button in self.__m_tools.items():
                button.configure(state="normal" if on or name == self.NEW else "disabled")
            return on
        except Exception:
            return False
        finally:
            pass

    def m_say_size(self, text: str, good: bool) -> bool:
        """Show the size of the network, or why it cannot take part yet."""
        try:
            self.__m_size.configure(text=text, text_color=T.MUTED if good else T.WARNING)
            return good
        except Exception:
            return False
        finally:
            pass
