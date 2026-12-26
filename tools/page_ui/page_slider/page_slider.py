"""A slider."""

from typing import Any

from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_event import PageEvent
from tools.page_ui.page_widget import PageWidget


class PageSlider(PageWidget):
    """The knob goes where the mouse is while it is held. The wheel does not move it: a page
    learns of a new value when the mouse is released, and a turned wheel has no such end.
    """

    LOOK: dict[str, Any] = {
        "width": 200, "height": 16, "border_width": 6, "fg_color": "#4A4D50",
        "progress_color": "#AAB0B5", "button_color": "#1F6AA5", "button_hover_color": "#144870",
        "from_": 0.0, "to": 1.0, "number_of_steps": None, "state": "normal", "command": None,
    }

    def __init__(self, parent: Any, **options: Any) -> None:
        """It begins in the middle."""
        try:
            super().__init__(parent, **options)
            self.m_value: float = (self.m_options["from_"] + self.m_options["to"]) / 2
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageSlider: {exc}") from exc
        finally:
            pass

    def m_draw(self, brush: PageBrush) -> bool:
        """Draw the track, the part before the knob in its own colour, and the knob."""
        try:
            look, (wide, high) = self.m_options, self.m_box[2:]
            border, knob = self.m_px(look["border_width"]), min(high, self.m_px(look["height"]))
            top, span = (high - knob) // 2, look["to"] - look["from_"]
            share = (self.m_value - look["from_"]) / span if span else 0.0
            place, bar = share * (wide - knob), knob - 2 * border
            brush.m_box(border, top + border, wide - 2 * border, bar, look["fg_color"], bar)
            brush.m_box(border, top + border, place + knob / 2 - border, bar,
                        look["progress_color"], bar)
            lit = self.m_over and look["state"] == "normal"
            colour = look["button_hover_color" if lit else "button_color"]
            brush.m_box(place, top, knob, knob, colour, knob)
            return lit
        except Exception:
            raise
        finally:
            pass

    def m_mouse(self, kind: str, event: PageEvent) -> bool:
        """Follow the mouse."""
        try:
            if kind in ("enter", "leave"):
                return self.m_redraw()
            if kind not in ("press", "drag") or self.m_options["state"] != "normal":
                return False
            look = self.m_options
            share = min(1.0, max(0.0, event.x / max(1, self.m_box[2])))
            self.m_set(look["from_"] + share * (look["to"] - look["from_"]))
            if look["command"] is not None:
                look["command"](self.m_value)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_set(self, value: float) -> bool:
        """Show a value without calling the command."""
        try:
            look = self.m_options
            value = min(look["to"], max(look["from_"], float(value)))
            if look["number_of_steps"]:
                step = (look["to"] - look["from_"]) / look["number_of_steps"]
                value = look["to"] - round((look["to"] - value) / step) * step
            if value == self.m_value:
                return False
            self.m_value = value
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_get(self) -> float:
        """Return the value."""
        try:
            return self.m_value
        except Exception:
            raise
        finally:
            pass

    def m_cursor(self) -> str:
        """Show a hand while it can be moved."""
        try:
            return self.HAND if self.m_options["state"] == "normal" else ""
        except Exception:
            raise
        finally:
            pass
