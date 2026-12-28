"""A labelled slider with an exact number field."""

from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.torch_module_host import TorchModuleHost


class ValueSlider:
    """The change is reported when the mouse is released or Enter is pressed, not in between.

    A live slider also reports every possible number while it is typed. One with a step slides
    in such steps and shows whole numbers; there a typed number also counts when its field is left.
    """

    def __init__(
        self, parent: Any, title: str, low: float, high: float, on_change: Callable[[float], Any],
        live: bool = False, step: float = 0.0,
    ) -> None:
        """Build title, number field and slider."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_low: float = low
            self.__m_high: float = high
            self.__m_form: str = ".0f" if step else ".2f"
            self.__m_text: str = ""
            self.__m_on_change: Callable[[float], Any] = on_change
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            self.m_frame.grid_columnconfigure(0, weight=1)
            ui.CTkLabel(
                self.m_frame, text=title, font=T.s_Font(12), text_color=T.MUTED, anchor="w"
            ).grid(row=0, column=0, sticky="w")
            self.__m_field: Any = ui.CTkEntry(
                self.m_frame, width=76, height=26, font=T.s_Font(12), justify="right",
                fg_color=T.RAISED, border_color=T.BORDER, text_color=T.TEXT,
            )
            self.__m_field.grid(row=0, column=1, sticky="e")
            self.__m_slider: Any = ui.CTkSlider(
                self.m_frame, from_=low, to=high, command=self.__m_sliding, height=16,
                button_color=T.ACCENT, button_hover_color=T.ACCENT_LIGHT,
                progress_color=T.ACCENT, fg_color=T.RAISED,
                number_of_steps=round((high - low) / step) if step else None,
            )
            self.__m_slider.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 8))
            self.__m_slider.bind("<ButtonRelease-1>", lambda _: self.__m_report(False))
            self.__m_field.bind("<Return>", lambda _: self.__m_report(True))
            if step:
                self.__m_field.bind("<FocusOut>", lambda _: self.m_leave())
            if live:
                self.__m_field.bind("<KeyRelease>", lambda _: self.__m_typing())
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ValueSlider: {exc}") from exc
        finally:
            pass

    def m_set(self, value: float) -> bool:
        """Show a value without reporting it."""
        try:
            self.__m_slider.set(value)
            return self.__m_sliding(value)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_shown(self) -> str:
        """Return the number in the field."""
        try:
            return str(self.__m_field.get())
        except Exception as exc:
            return AppLog.s_Handled(exc, "")
        finally:
            pass

    def m_leave(self) -> bool:
        """Take over a typed number when its field is left; nonsense is put back."""
        try:
            if self.__m_field.get() == self.__m_text:
                return False
            if self.__m_report(True):
                return True
            self.__m_field.delete(0, "end")
            self.__m_field.insert(0, self.__m_text)
            return False
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_get(self) -> float:
        """Return the shown value."""
        try:
            return float(self.__m_slider.get())
        except Exception as exc:
            return AppLog.s_Handled(exc, self.__m_low)
        finally:
            pass

    def __m_sliding(self, value: float) -> bool:
        """Keep the number next to the slider up to date."""
        try:
            self.__m_field.delete(0, "end")
            self.__m_text = f"{float(value):{self.__m_form}}"
            self.__m_field.insert(0, self.__m_text)
            self.__m_field.configure(border_color=T.BORDER)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_read(self) -> float:
        """Return the typed number; "7,5" and "75 %" are understood too."""
        try:
            return float(self.__m_field.get().replace(",", ".").replace("%", "").strip())
        except ValueError:
            raise
        finally:
            pass

    def __m_typing(self) -> bool:
        """Report a number while it is typed; the frame shows one that is not possible."""
        try:
            value = self.__m_read()
            if not self.__m_low <= value <= self.__m_high:
                raise ValueError(f"{value} is not possible")
            self.__m_field.configure(border_color=T.BORDER)
            if f"{value:.2f}" != f"{self.m_get():.2f}":  # moving the cursor changes nothing
                self.__m_slider.set(value)
                self.__m_on_change(value)
            return True
        except ValueError as exc:
            AppLog.s_Expected(exc, None)
            self.__m_field.configure(border_color=T.WARNING)
            return False
        finally:
            pass

    def __m_report(self, typed: bool) -> bool:
        """Hand over the new value; nonsense in the field is ignored."""
        try:
            value = self.__m_read() if typed else float(self.__m_slider.get())
            value = max(self.__m_low, min(self.__m_high, value))
            self.m_set(value)
            self.__m_on_change(value)
            return True
        except ValueError as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass
