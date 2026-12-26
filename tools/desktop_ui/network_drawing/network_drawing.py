"""A network as neurons and connections, with zoom and picking."""

import time
from math import ceil
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.network_drawing.utils import (
    EDGE,
    Drawing_Curves,
    Drawing_Prepare,
    Drawing_Spread,
)
from tools.vad_training.network_canvas import NetworkCanvas
from tools.vad_training.network_canvas.utils import (
    Network_Label,
    Network_Label_Places,
    Network_Names,
)
from tools.vad_training.torch_module_host import TorchModuleHost


class NetworkDrawing:
    """Blue connections push up, orange ones push down, dashed ones hear the step before.

    The connections are drawn once and only moved by the graphics card when the user zooms.
    Neurons and words keep their size, so they are placed again. The wheel zooms at the mouse,
    dragging moves, a click shows weights, a double click beside everything shows the whole
    network again.
    """

    REACH: int = 10  # pixels at 100 % around a neuron or a connection that take it
    CLICK: int = 4  # pixels; more is a drag
    NEAREST: float = 1.0
    FARTHEST: float = 12.0
    WHEEL: float = 1.2
    SMALLEST: float = 9.0  # pixels at 100 %, height of a name
    SETTLE_SECONDS: float = 0.25  # after the last move the labels look for new places
    VEIL: int = 190  # of 255; how much the other connections fade behind a picked one
    SIZES: tuple[float, ...] = (6.0, 8.0, 9.0, 11.0)  # band and width, hidden, kind, "Open"

    def __init__(self, parent: int | str, theme: DesktopTheme) -> None:
        """Make the drawing area; it fills parent, a child window without padding."""
        try:
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_ui: Any = ui
            self.__m_theme: DesktopTheme = theme
            self.__m_parent: int | str = parent
            self.__m_view: dict[str, Any] | None = None
            self.__m_message: str = ""
            self.__m_size: tuple[int, int] = (0, 0)
            self.__m_places: dict[int, tuple[float, float]] = {}
            self.__m_curves: list[list[tuple[float, float]]] = []
            self.__m_high: float = 0.0  # of the names of the inputs
            self.__m_spots: list[tuple[float, float]] = []  # of the labels, in the layout
            self.__m_moved: float = 0.0  # when it was last moved; 0: the labels are in place
            self.__m_held: tuple[float, float] | None = None  # the middle when a drag began
            self.__m_pressed: tuple[float, float] = (0.0, 0.0)
            self.m_picked: tuple[int, ...] | None = None
            self.m_zoom: float = self.NEAREST
            self.m_offset: tuple[float, float] = (0.0, 0.0)
            self.m_canvas: int = ui.add_drawlist(parent=parent, width=100, height=100)
            self.__m_far: int = ui.add_draw_node(parent=self.m_canvas)
            self.__m_veil: int = ui.draw_rectangle(
                (0, 0), (1, 1), parent=self.m_canvas, show=False, color=(0, 0, 0, 0),
                fill=DesktopTheme.s_Colour("CANVAS", self.VEIL))
            self.__m_near: int = ui.add_draw_node(parent=self.m_canvas)
            self.__m_front: int = ui.add_draw_layer(parent=self.m_canvas)
            with ui.handler_registry():
                ui.add_mouse_wheel_handler(callback=lambda _s, steps: self.__m_wheel(steps))
                ui.add_mouse_click_handler(0, callback=lambda: self.__m_press())
                ui.add_mouse_drag_handler(
                    0, threshold=self.CLICK,
                    callback=lambda _s, moved: self.__m_drag(moved[1], moved[2]))
                ui.add_mouse_release_handler(0, callback=lambda: self.__m_release())
                ui.add_mouse_double_click_handler(0, callback=lambda: self.__m_double())
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize NetworkDrawing: {exc}") from exc
        finally:
            pass

    def m_show(self, view: dict[str, Any] | None, message: str = "") -> bool:
        """Draw a network in the form that NetworkCanvas uses, or a message.

        A view that went through Drawing_Prepare in another thread is taken as it is.
        """
        try:
            self.__m_message = message
            self.__m_view = None if view is None else Drawing_Prepare(view)
            known = set() if self.__m_view is None else {
                (link["source"], link["target"]) for link in self.__m_view["links"]} | {
                (node["id"],) for node in self.__m_view["nodes"]}
            if self.m_picked not in known:
                self.m_picked = None
            return self.__m_arrange()
        except Exception as exc:
            raise RuntimeError(f"the network cannot be drawn: {exc}") from exc
        finally:
            pass

    def m_fit(self) -> bool:
        """Use all the room of the parent, and place labels after a move; True for a change."""
        try:
            if self.__m_moved and time.monotonic() - self.__m_moved > self.SETTLE_SECONDS:
                self.__m_paint()
            wide, high = self.__m_ui.get_item_rect_size(self.__m_parent)
            size = max(100, int(wide)), max(100, int(high))
            if size == self.__m_size:
                return False
            self.__m_size = size
            self.__m_ui.configure_item(self.m_canvas, width=size[0], height=size[1])
            self.__m_ui.configure_item(self.__m_veil, pmax=size)
            self.__m_arrange()
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_arrange(self) -> bool:
        """Place everything for this size and draw all connections."""
        try:
            ui, view = self.__m_ui, self.__m_view
            ui.delete_item(self.__m_far, children_only=True)
            self.__m_curves = []
            if self.__m_size == (0, 0):
                return False
            if view is None:
                return self.__m_paint()
            scale = self.__m_theme.m_scale
            bands, _ = Network_Names(N.OUTPUT_COUNT)
            inputs = [node for node in view["nodes"] if node["id"] < 0]
            self.__m_high = min(self.__m_theme.m_px(DesktopTheme.FONT_SIZE - 2), max(
                self.SMALLEST * scale, (self.__m_size[1] - 2 * EDGE * scale) / (len(inputs) or 1)))
            names = max((self.__m_wide(node.get("name") or bands[-node["id"] - 1], self.__m_high)
                         for node in inputs), default=0.0) + 20.0 * scale
            self.__m_places = Drawing_Spread(view["places"], self.__m_size, scale, names)
            self.__m_curves = Drawing_Curves(view, self.__m_places)
            strongest = max((abs(link["weight"]) for link in view["links"]), default=0.0) or 1.0
            order = sorted(range(len(view["links"])),
                           key=lambda place: abs(view["links"][place]["weight"]))
            for place in order:  # weak ones first, below the others
                link = view["links"][place]
                strength = abs(link["weight"]) / strongest
                alpha = int(70 + 170 * strength) if link["target"] in view["useful"] else 45
                self.__m_line(self.__m_far, place, 0.6 * alpha if link["back"] else alpha, strength)
            return self.__m_paint()
        except Exception:
            raise
        finally:
            pass

    def __m_line(self, parent: int, place: int, alpha: float, strength: float) -> bool:
        """Draw one connection."""
        try:
            ui, link = self.__m_ui, dict(self.__m_view or {})["links"][place]
            curve = self.__m_curves[place]
            tone = NetworkCanvas.UP if link["weight"] >= 0 else NetworkCanvas.DOWN
            look = {"parent": parent, "color": (*tone, int(alpha)),
                    "thickness": max(1.0, (1.0 + 3.6 * strength) * self.__m_theme.m_scale)}
            if link["back"]:
                for piece in range(0, len(curve) - 1, 2):
                    ui.draw_line(curve[piece], curve[piece + 1], **look)
            else:
                ui.draw_polyline(curve, **look)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_shown(self, place: tuple[float, float]) -> tuple[float, float]:
        """Return where a place of the layout is on the screen."""
        try:
            return (place[0] * self.m_zoom + self.m_offset[0],
                    place[1] * self.m_zoom + self.m_offset[1])
        except Exception:
            raise
        finally:
            pass

    def __m_paint(self, moving: bool = False) -> bool:
        """Move the connections, and put what is picked, neurons and words on top of them.

        While it moves, labels stay beside their connections: finding places takes too long.
        """
        try:
            ui, view, picked = self.__m_ui, self.__m_view, self.m_picked
            self.__m_moved = time.monotonic() if moving and picked is not None else 0.0
            if self.__m_size == (0, 0):
                return False  # m_fit draws it
            for item in (self.__m_near, self.__m_front):
                ui.delete_item(item, children_only=True)
            ui.configure_item(self.__m_veil, show=picked is not None)
            if view is None:
                if self.__m_message:
                    ui.draw_text((self.__m_size[0] / 3, self.__m_size[1] / 2), self.__m_message,
                                 parent=self.__m_front, color=DesktopTheme.s_Colour("MUTED"),
                                 size=self.__m_theme.m_px(DesktopTheme.FONT_SIZE))
                return False
            for item in (self.__m_far, self.__m_near):
                ui.apply_transform(item, ui.create_translation_matrix(self.m_offset)
                                   * ui.create_scale_matrix((self.m_zoom, self.m_zoom)))
            chosen = [] if picked is None else [
                place for place, link in enumerate(view["links"]) if (
                    picked[0] in (link["source"], link["target"]) if len(picked) == 1
                    else picked == (link["source"], link["target"]))]
            for place in chosen:
                self.__m_line(self.__m_near, place, 255, 0.4)
            near = {end for place in chosen for end in (
                view["links"][place]["source"], view["links"][place]["target"])} | set(picked or ())
            bands, names = Network_Names(N.OUTPUT_COUNT)
            for node in view["nodes"]:
                self.__m_neuron(node, picked is not None and node["id"] not in near, bands, names)
            return self.__m_labels(chosen, moving)
        except Exception:
            raise
        finally:
            pass

    def __m_neuron(
        self, node: dict[str, Any], faded: bool, bands: list[str], names: list[str]
    ) -> bool:
        """Draw a neuron with its name; one without any effect stays dark."""
        try:
            ui, key, theme, view = self.__m_ui, node["id"], self.__m_theme, self.__m_view or {}
            x, y = self.__m_shown(self.__m_places[key])
            decides = 0 <= key < N.BAND_FIRST  # "Open" and the kinds of voice
            kind = 3 if key == N.OPEN else 2 if decides else int(key >= N.OUTPUT_COUNT)
            size = self.SIZES[kind] * theme.m_scale
            if key < 0:  # many inputs stand close together until the user zooms
                size = min(size, 0.45 * self.__m_high * self.m_zoom)
            alive = key in view["useful"] and not faded
            tone = "SUCCESS" if decides else "ACCENT_LIGHT" if key > 0 else "CYAN"
            ring = DesktopTheme.s_Colour(tone if alive else "BORDER" if faded else "DIM")
            core = ring if key >= N.OUTPUT_COUNT or key == N.OPEN else DesktopTheme.s_Colour(
                "PANEL")
            if node.get("gated"):  # a ring around neurons with gates
                ui.draw_circle((x, y), size + 3.4 * theme.m_scale, color=ring,
                               parent=self.__m_front)
            ui.draw_circle((x, y), size, color=ring, fill=core, thickness=2.2 * theme.m_scale,
                           parent=self.__m_front)
            if key >= N.OUTPUT_COUNT or (key < 0 and (key + 1) % self.__m_every()):
                return alive
            text = (node.get("name") or bands[-key - 1]) if key < 0 else names[key]
            high, gap = theme.m_px(DesktopTheme.FONT_SIZE - 2), size + theme.m_px(11)
            if key < 0:
                high = min(high, self.__m_high * self.m_zoom)
            wide = self.__m_wide(text, high)
            ui.draw_text((x - gap - wide if key < 0 else x + gap, y - high / 2), text, size=high,
                         color=DesktopTheme.s_Colour("TEXT" if alive else "DIM"),
                         parent=self.__m_front)
            return alive
        except Exception:
            raise
        finally:
            pass

    def __m_every(self) -> int:
        """Return that every so many inputs have room for a name; zooming shows more."""
        try:
            count = sum(node["id"] < 0 for node in dict(self.__m_view or {})["nodes"])
            apart = (self.__m_size[1] - 2 * EDGE * self.__m_theme.m_scale) / max(1, count)
            return max(1, ceil(self.SMALLEST * self.__m_theme.m_scale / (apart * self.m_zoom)))
        except Exception:
            raise
        finally:
            pass

    def __m_wide(self, text: str, high: float) -> float:
        """Return how wide a text of this height is; 0 before the first picture."""
        try:
            size = self.__m_ui.get_text_size(text)
            return float(size[0]) * high / float(size[1]) if size and size[1] else 0.0
        except Exception:
            raise
        finally:
            pass

    def __m_labels(self, chosen: list[int], moving: bool) -> bool:
        """Write weight and delay on the picked connections, the strongest first."""
        try:
            if not chosen or self.__m_view is None or self.m_picked is None:
                return False
            ui, high = self.__m_ui, self.__m_theme.m_px(DesktopTheme.FONT_SIZE - 3)
            chosen = sorted(chosen, key=lambda place: -abs(self.__m_view_link(place)["weight"]))
            links = [self.__m_view_link(place) for place in chosen]
            texts = [Network_Label(link) for link in links]
            sizes = [(self.__m_wide(text, high) + 8.0, high + 2.0) for text in texts]
            if not moving or len(self.__m_spots) != len(chosen):
                self.__m_spots = [
                    ((x - self.m_offset[0]) / self.m_zoom, (y - self.m_offset[1]) / self.m_zoom)
                    for x, y in Network_Label_Places(
                        links, [[self.__m_shown(point) for point in self.__m_curves[place]]
                                for place in chosen],
                        self.m_picked[0] if len(self.m_picked) == 1 else None, sizes,
                        [self.__m_shown(place) for place in self.__m_places.values()])]
            spots = [self.__m_shown(spot) for spot in self.__m_spots]
            for link, text, (x, y), (wide, tall) in zip(links, texts, spots, sizes, strict=True):
                low, top = (x - wide / 2, y - tall / 2), (x + wide / 2, y + tall / 2)
                ui.draw_rectangle(low, top, color=DesktopTheme.s_Colour("BORDER"), rounding=4,
                                  fill=DesktopTheme.s_Colour("PANEL"), parent=self.__m_front)
                pushes = link["weight"] or sum(link.get("gates", ()))
                tone = NetworkCanvas.UP if pushes >= 0 else NetworkCanvas.DOWN
                ui.draw_text((low[0] + 4.0, low[1] + 1.0), text, size=high, color=(*tone, 255),
                             parent=self.__m_front)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_view_link(self, place: int) -> dict[str, Any]:
        """Return a connection by its place."""
        try:
            return dict(self.__m_view or {})["links"][place]
        except Exception:
            raise
        finally:
            pass

    def m_find(self, x: float, y: float) -> tuple[int, ...] | None:
        """Return the neuron or the connection at a place of the drawing."""
        try:
            if self.__m_view is None:
                return None
            reach = self.REACH * self.__m_theme.m_scale
            for key, place in self.__m_places.items():
                there = self.__m_shown(place)
                if (there[0] - x) ** 2 + (there[1] - y) ** 2 <= (1.3 * reach) ** 2:
                    return (key,)
            where = ((x - self.m_offset[0]) / self.m_zoom, (y - self.m_offset[1]) / self.m_zoom)
            best, found = (0.6 * reach / self.m_zoom) ** 2, None
            for link, curve in zip(self.__m_view["links"], self.__m_curves, strict=True):
                for (x1, y1), (x2, y2) in zip(curve, curve[1:], strict=False):
                    along, down = x2 - x1, y2 - y1
                    long = along * along + down * down or 1.0
                    part = ((where[0] - x1) * along + (where[1] - y1) * down) / long
                    part = min(1.0, max(0.0, part))
                    away = (x1 + part * along - where[0]) ** 2 + (y1 + part * down - where[1]) ** 2
                    if away < best:
                        best, found = away, (link["source"], link["target"])
            return found
        except Exception:
            raise
        finally:
            pass

    def m_select(self, item: tuple[int, ...] | None) -> bool:
        """Show the weights of a neuron (id,) or a connection (source, target); None: of none."""
        try:
            self.m_picked = item
            return self.__m_paint()
        except Exception:
            raise
        finally:
            pass

    def m_zoom_at(self, steps: float, x: float, y: float) -> bool:
        """Zoom while the place under the mouse stays where it is."""
        try:
            zoom = min(self.FARTHEST, max(self.NEAREST, self.m_zoom * self.WHEEL**steps))
            grown = zoom / self.m_zoom
            self.m_zoom = zoom
            return self.m_move(x - grown * (x - self.m_offset[0]), y - grown * (
                y - self.m_offset[1]))
        except Exception:
            raise
        finally:
            pass

    def m_move(self, x: float, y: float) -> bool:
        """Put the drawing somewhere else; it always fills the whole area."""
        try:
            wide, high = self.__m_size
            self.m_offset = (min(0.0, max(wide * (1.0 - self.m_zoom), x)),
                             min(0.0, max(high * (1.0 - self.m_zoom), y)))
            return self.__m_paint(True)
        except Exception:
            raise
        finally:
            pass

    def __m_mouse(self) -> tuple[float, float] | None:
        """Return the mouse in the drawing, or None when it is elsewhere."""
        try:
            if not self.__m_ui.is_item_hovered(self.m_canvas):
                return None
            x, y = self.__m_ui.get_drawing_mouse_pos()
            return float(x), float(y)
        except Exception:
            raise
        finally:
            pass

    def __m_wheel(self, steps: float) -> bool:
        """The wheel was turned."""
        try:
            mouse = self.__m_mouse()
            return mouse is not None and self.m_zoom_at(steps, *mouse)
        except Exception:
            raise
        finally:
            pass

    def __m_press(self) -> bool:
        """The mouse went down: a click or the begin of a drag."""
        try:
            mouse = self.__m_mouse()
            self.__m_held = None if mouse is None else self.m_offset
            self.__m_pressed = mouse or self.__m_pressed
            return mouse is not None
        except Exception:
            raise
        finally:
            pass

    def __m_drag(self, along: float, down: float) -> bool:
        """The mouse moves while it is down."""
        try:
            held = self.__m_held
            return held is not None and self.m_move(held[0] + along, held[1] + down)
        except Exception:
            raise
        finally:
            pass

    def __m_release(self) -> bool:
        """The mouse went up: without a drag it was a click."""
        try:
            held, self.__m_held, mouse = self.__m_held, None, self.__m_mouse()
            if held is None or mouse is None or max(
                abs(mouse[0] - self.__m_pressed[0]), abs(mouse[1] - self.__m_pressed[1])
            ) > self.CLICK:
                return False
            return self.m_select(self.m_find(*mouse))
        except Exception:
            raise
        finally:
            pass

    def __m_double(self) -> bool:
        """Show the whole network again; on a neuron it was a click and the begin of a drag."""
        try:
            mouse = self.__m_mouse()
            if mouse is None or self.m_find(*mouse) is not None:
                return False
            self.m_zoom = self.NEAREST
            return self.m_move(0.0, 0.0)
        except Exception:
            raise
        finally:
            pass
