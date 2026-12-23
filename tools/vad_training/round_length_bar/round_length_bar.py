"""The settings of a round, one line for each subject."""

from collections.abc import Callable
from typing import Any

from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.torch_module_host import TorchModuleHost


class RoundLengthBar:
    """A number counts when Enter is pressed or the field is left; a wrong one is put back."""

    LINES: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
        ("Minutes of a round", (
            ("GRU", RoundClock.GRU), ("HYBRID and NEAT", RoundClock.OTHERS),
            ("HYBRID 5 and NEAT 1 at most", RoundClock.LONG), ("hung after", RoundClock.HUNG))),
        ("Copy of the best GRU", (
            ("at minute", RoundClock.COPY), ("search minutes", RoundClock.SEARCH),
            ("screening %", RoundClock.SCREEN), ("versions", RoundClock.VERSIONS))),
        ("Sizes it tries", (
            ("neurons", RoundClock.NEURONS_MIN), ("to", RoundClock.NEURONS_MAX),
            ("links", RoundClock.LINKS_MIN), ("to", RoundClock.LINKS_MAX),
            ("per batch", RoundClock.BATCH), ("finalists", RoundClock.FINALISTS))),
        ("HYBRID best to NEAT", (
            ("networks made", RoundClock.SHARED), ("protected generations", RoundClock.PROTECTED),
            ("unchanged up to neurons", RoundClock.GUEST_NEURONS))),
        ("Graphics card", (
            ("limit %", RoundClock.CARD), ("MB for GRU", RoundClock.NEEDS_GRU),
            ("HYBRID", RoundClock.NEEDS_HYBRID), ("NEAT", RoundClock.NEEDS_NEAT))),
    )

    def __init__(self, parent: Any, clock: RoundClock, on_message: Callable[[str], Any]) -> None:
        """Build the line inside parent."""
        try:
            ui: Any = TorchModuleHost().m_require("customtkinter")
            self.__m_clock: RoundClock = clock
            self.__m_on_message: Callable[[str], Any] = on_message
            self.__m_fields: dict[str, Any] = {}
            self.m_frame: Any = ui.CTkFrame(parent, fg_color="transparent")
            look = {"font": T.s_Font(12), "text_color": T.MUTED}
            for title, parts in self.LINES:
                line = ui.CTkFrame(self.m_frame, fg_color="transparent")
                line.pack(side="top", anchor="w", pady=1)
                ui.CTkLabel(line, text=title, width=150, anchor="w", **look).pack(side="left")
                for label, part in parts:
                    ui.CTkLabel(line, text=label, **look).pack(side="left", padx=(8, 4))
                    field = ui.CTkEntry(
                        line, width=56, height=24, font=T.s_Font(12), justify="center",
                        fg_color=T.RAISED, border_color=T.BORDER, text_color=T.TEXT,
                    )
                    field.pack(side="left")
                    field.bind("<Return>", lambda _: self.__m_save())
                    field.bind("<FocusOut>", lambda _: self.__m_save())
                    self.__m_fields[part] = field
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
            self.__m_on_message("Saved. It counts for what starts from now on.")
            return True
        except (OSError, ValueError) as exc:
            return not self.__m_on_message(f"Not saved. {exc}.")
        finally:
            self.__m_show(known)
