"""One line that says how long a round trains, with its two numbers to change."""

from collections.abc import Callable
from typing import Any

from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.torch_module_host import TorchModuleHost


class RoundLengthBar:
    """A number counts when Enter is pressed or the field is left; a wrong one is put back."""

    def __init__(self, parent: Any, clock: RoundClock, on_message: Callable[[str], Any]) -> None:
        """Build the line inside parent."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_clock: RoundClock = clock
            self.__m_on_message: Callable[[str], Any] = on_message
            self.__m_fields: dict[str, Any] = {}
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            look = {"font": T.s_Font(12), "text_color": T.MUTED}
            for before, part in (("Every round trains GRU for", clock.GRU),
                                 ("minutes, then HYBRID and NEAT together for", clock.OTHERS)):
                ui.CTkLabel(self.m_frame, text=before, **look).pack(side="left", padx=(0, 6))
                field = ui.CTkEntry(
                    self.m_frame, width=48, height=26, font=T.s_Font(12), justify="center",
                    fg_color=T.RAISED, border_color=T.BORDER, text_color=T.TEXT,
                )
                field.pack(side="left", padx=(0, 6))
                field.bind("<Return>", lambda _: self.__m_save())
                field.bind("<FocusOut>", lambda _: self.__m_save())
                self.__m_fields[part] = field
            ui.CTkLabel(
                self.m_frame, text="minutes. Runs that cannot train at the same time share them.",
                **look,
            ).pack(side="left")
            self.__m_show(clock.m_get())
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize RoundLengthBar: {exc}") from exc
        finally:
            pass

    def __m_show(self, minutes: dict[str, float]) -> bool:
        """Write the numbers into the fields."""
        try:
            for part, field in self.__m_fields.items():
                field.delete(0, "end")
                field.insert(0, f"{minutes[part]:g}")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_save(self) -> bool:
        """Store what was typed when it differs from what counts."""
        known = self.__m_clock.m_get()
        try:
            typed = {part: float(field.get()) for part, field in self.__m_fields.items()}
            if typed == known:
                return False
            known = self.__m_clock.m_set(typed)
            self.__m_on_message(
                f"Saved for runs that start from now on: {known[RoundClock.GRU]:g} minutes for "
                f"a GRU, {known[RoundClock.OTHERS]:g} for HYBRID and NEAT, and "
                f"{known[RoundClock.OTHERS] * RoundClock.LONG_TIMES:.0f} for HYBRID 5 and NEAT 1."
            )
            return True
        except (OSError, ValueError):
            low, high = RoundClock.LOWEST, RoundClock.HIGHEST
            return not self.__m_on_message(f"Not saved. Enter minutes from {low:g} to {high:g}.")
        finally:
            self.__m_show(known)
