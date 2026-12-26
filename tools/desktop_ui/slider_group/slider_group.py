"""Sliders whose sum stays the same, each with a lock."""

from collections.abc import Callable
from typing import Any

from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.slim_slider import SlimSlider
from tools.vad_training.split_sliders.utils import Split_Fit, Split_Move, Split_Round
from tools.vad_training.torch_module_host import TorchModuleHost


class SliderGroup:
    """Follows the same rules as SplitSliders of today's window.

    While a slider is held, all values are worked out from where they were when it was taken, so
    moving back restores them. The change is reported when it is let go.
    """

    LOCK: str = "Lock"
    LOCKED: str = "Locked"
    STUCK: str = "Unlock another value: nothing can make room for this one."
    WIDE: int = 438  # at 100 %
    LOCK_WIDE: int = 50
    LOCK_HIGH: int = 20

    def __init__(
        self, parent: int | str, parts: tuple[tuple[str, str, str, float, float], ...],
        total: float, step: float, on_change: Callable[[dict[str, float]], str],
        theme: DesktopTheme,
    ) -> None:
        """Build a line per (name, label, colour, least, most); on_change returns why not, or ""."""
        try:
            self.__m_ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_total: float = total
            self.__m_step: float = step
            self.__m_on_change: Callable[[dict[str, float]], str] = on_change
            self.__m_limits: dict[str, tuple[float, float]] = {
                name: (least, most) for name, _, _, least, most in parts}
            self.__m_start: dict[str, float] | None = None  # when the slider was taken
            self.m_values: dict[str, float] = {}
            self.m_locked: set[str] = set()
            self.m_sliders: dict[str, int] = {}
            self.__m_slim: dict[str, SlimSlider] = {}
            self.m_locks: dict[str, int] = {}
            self.m_frame: int = self.__m_ui.add_group(parent=parent)
            for name, label, colour, *_ in parts:
                self.__m_build(name, label, colour, theme)
            self.m_problem: int = self.__m_ui.add_text(
                "", parent=self.m_frame, wrap=0, color=DesktopTheme.s_Colour("WARNING"))
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SliderGroup: {exc}") from exc
        finally:
            pass

    def __m_build(self, name: str, label: str, colour: str, theme: DesktopTheme) -> bool:
        """Make slider and lock of one value."""
        try:
            slim = SlimSlider(
                self.m_frame, label, colour, self.__m_limits[name], self.WIDE, self.LOCK_WIDE,
                lambda value: self.m_slide(name, value), self.m_release, theme)
            self.__m_slim[name], self.m_sliders[name] = slim, slim.m_item
            self.m_locks[name] = theme.m_button(
                slim.m_frame, self.LOCK, lambda: self.m_lock(name), self.LOCK_WIDE,
                self.LOCK_HIGH, pos=slim.m_right)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_draw(self, values: dict[str, float]) -> bool:
        """Put values into the sliders."""
        try:
            self.m_values = values
            for name, value in values.items():
                self.__m_slim[name].m_show(value, f"{value:,.0f}", name in self.m_locked)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_paint(self) -> bool:
        """Show which values are locked."""
        try:
            for name, button in self.m_locks.items():
                held = name in self.m_locked
                self.__m_ui.configure_item(button, label=self.LOCKED if held else self.LOCK)
            return self.__m_draw(self.m_values)
        except Exception:
            raise
        finally:
            pass

    def m_show(self, values: dict[str, float], anew: bool = False) -> bool:
        """Show stored values, scaled to the sum; anew opens the locks.

        Nothing changes while a slider is held.
        """
        try:
            if self.__m_start is not None:
                return False
            if anew:
                self.m_locked.clear()
                self.__m_ui.set_value(self.m_problem, "")
            self.__m_paint()
            fitted = Split_Fit(values, self.__m_total, self.__m_limits)
            return self.__m_draw(Split_Round(fitted, self.__m_step, self.__m_limits))
        except Exception:
            raise
        finally:
            pass

    def m_lock(self, name: str) -> bool:
        """Lock a value or open it again; returns whether it is locked now."""
        try:
            self.m_locked.symmetric_difference_update({name})
            self.__m_ui.set_value(self.m_problem, "")
            self.__m_paint()
            return name in self.m_locked
        except Exception:
            raise
        finally:
            pass

    def m_slide(self, name: str, value: float) -> bool:
        """A slider is being moved: the others follow."""
        try:
            if self.__m_start is None:
                self.__m_start = dict(self.m_values)
            free = set(self.m_values) - self.m_locked - {name}
            self.__m_ui.set_value(self.m_problem, "" if free else self.STUCK)
            return self.__m_draw(Split_Move(
                self.__m_start, name, float(value), self.m_locked, self.__m_step, self.__m_limits))
        except Exception:
            raise
        finally:
            pass

    def m_release(self) -> bool:
        """The slider was let go: hand over the values; refused ones are put back."""
        try:
            before, self.__m_start = self.__m_start, None
            if before is None or before == self.m_values:
                return False
            problem = self.__m_on_change(dict(self.m_values))
            self.__m_ui.set_value(self.m_problem, problem)
            if problem:
                self.__m_draw(before)
            return not problem
        except Exception:
            raise
        finally:
            pass
