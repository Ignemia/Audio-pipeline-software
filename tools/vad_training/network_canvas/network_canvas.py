"""Draws a network smoothly and reports hovers, clicks and drags; used in every tab."""

import tkinter as tk
from collections.abc import Callable
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.network_canvas.utils import (
    Network_Curve,
    Network_Label,
    Network_Label_Places,
    Network_Levels,
    Network_Names,
    Network_Places,
    Network_Trim,
    Network_Useful,
    Network_Within,
)
from tools.vad_training.torch_module_host import TorchModuleHost


class NetworkCanvas:
    """Blue links push up, orange ones push down, dashed ones look one step back in time.

    The picture is drawn at double size and scaled down, which tkinter's own lines cannot do.
    A click on a neuron or link shows the weights, and the delay of links that have one.
    On an editable canvas every neuron stays where it was first drawn or moved to.
    """

    UP: tuple[int, int, int] = (56, 189, 248)
    DOWN: tuple[int, int, int] = (251, 139, 64)
    SHARP: int = 2
    REACH: float = 13.0
    APART: float = 30.0  # between a new neuron and those already there
    EDGE: float = 14.0
    LOOP: float = 36.0  # from a neuron up to the label of its link to itself

    def __init__(self, parent: Any, scale: float = 1.0) -> None:
        """Create the drawing area inside parent."""
        try:
            host = TorchModuleHost()
            self.__m_draw: Any = host.m_require("PIL.ImageDraw")
            self.__m_image: Any = host.m_require("PIL.Image")
            self.__m_fonts: Any = host.m_require("PIL.ImageFont")
            self.__m_photo: Any = host.m_require("PIL.ImageTk").PhotoImage
            self.__m_scale: float = scale
            self.m_widget: tk.Canvas = tk.Canvas(parent, bg=T.CANVAS, highlightthickness=0, bd=0)
            self.__m_view: dict[str, Any] = {}
            self.__m_levels: dict[int, int] = {}  # steps right inside a layer, once per network
            self.__m_within: set[tuple[int, int]] = set()  # links drawn as slants in a layer
            self.__m_places: dict[int, tuple[float, float]] = {}
            self.__m_moved: dict[int, tuple[float, float]] = {}
            self.__m_hover: tuple[int, ...] | None = None
            self.__m_picked: tuple[int, ...] | None = None
            self.__m_drag: tuple[int, float, float] | None = None
            self.__m_pending: bool = False
            self.__m_shown: Any = None
            self.__m_message: str = ""
            self.m_editable: bool = False
            self.m_moving: bool = False  # dragging moves instead of connecting
            self.m_on_moved: Callable[[], Any] = bool
            self.m_on_pick: Callable[[tuple[int, ...] | None], Any] = bool
            self.m_on_connect: Callable[[int, int], Any] = max
            self.m_on_hover: Callable[[tuple[int, ...] | None], Any] = bool
            for event, action in (
                ("<Configure>", self.__m_resized), ("<Motion>", self.__m_moving),
                ("<Leave>", self.__m_left), ("<Button-1>", self.__m_pressed),
                ("<B1-Motion>", self.__m_dragging), ("<ButtonRelease-1>", self.__m_released),
            ):
                self.m_widget.bind(event, action)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize NetworkCanvas: {exc}") from exc
        finally:
            pass

    def m_show(self, view: dict[str, Any] | None, message: str = "") -> bool:
        """Draw a network from Network_From_Model or Network_From_Genome, or a message."""
        try:
            self.__m_message = message
            self.__m_view = view or {}
            if view is not None and not self.m_editable:
                self.__m_view = Network_Trim(view)
            if view is not None and not self.m_editable:  # editing: undo may bring one back
                known = {node["id"] for node in view["nodes"]}
                self.__m_moved = {k: v for k, v in self.__m_moved.items() if k in known}
            self.__m_levels = Network_Levels(self.__m_view) if self.__m_view else {}
            self.__m_within = Network_Within(self.__m_view, self.__m_levels)
            self.__m_schedule()
            return view is not None
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_select(self, item: tuple[int, ...] | None) -> bool:
        """Mark a neuron (id,) or link (source, target)."""
        try:
            self.__m_picked = item
            self.__m_schedule()
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_forget_places(self) -> bool:
        """Return moved neurons to the automatic layout."""
        try:
            self.__m_moved.clear()
            self.__m_schedule()
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_get_places(self) -> dict[int, tuple[float, float]]:
        """Return the kept places as shares of the width and height."""
        try:
            return dict(self.__m_moved)
        except Exception as exc:
            return AppLog.s_Handled(exc, {})
        finally:
            pass

    def m_set_places(self, places: dict[int, tuple[float, float]]) -> bool:
        """Put neurons where they were saved; the others are arranged automatically."""
        try:
            self.__m_moved = dict(places)
            return self.__m_schedule()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_arrange(self, wide: float, high: float) -> bool:
        """Work out where everything is; while editing, new neurons look for a free spot."""
        try:
            places = Network_Places(self.__m_view, wide, high, self.__m_levels)
            taken = [(x * wide, y * high) for key, (x, y) in self.__m_moved.items()
                     if key in places]
            for key, (x, y) in places.items():
                if key in self.__m_moved:
                    places[key] = (self.__m_moved[key][0] * wide, self.__m_moved[key][1] * high)
                elif self.m_editable:
                    for _ in range(40):
                        if all(abs(x - a) + abs(y - b) >= self.APART for a, b in taken) or key < 0:
                            break
                        y = y + self.APART if y + self.APART < high - self.EDGE else self.APART
                        x += 3.0
                    places[key] = (x, y)
                    self.__m_moved[key] = (x / wide, y / high)
            self.__m_places = places
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_schedule(self) -> bool:
        """Draw once when the window is idle, however many changes came in."""
        try:
            if not self.__m_pending:
                self.__m_pending = True
                self.m_widget.after_idle(self.__m_render)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_font(self, size: float, bold: bool = False) -> Any:
        """Return a font of the window's family at drawing size."""
        try:
            pixels = int(size * self.__m_scale * self.SHARP)
            name = "segoeuib.ttf" if bold else "segoeui.ttf"
            try:
                return self.__m_fonts.truetype(name, pixels)
            except OSError as exc:
                return AppLog.s_Expected(exc, self.__m_fonts.load_default(pixels))
        except Exception:
            raise
        finally:
            pass

    def __m_render(self) -> bool:
        """Draw the picture and put it on the canvas."""
        try:
            self.__m_pending = False
            wide, high = self.m_widget.winfo_width(), self.m_widget.winfo_height()
            if wide < 60 or high < 60:
                return False
            size = (wide * self.SHARP, high * self.SHARP)
            picture = self.__m_image.new("RGB", size, T.CANVAS)
            brush = self.__m_draw.Draw(picture, "RGBA")
            if not self.__m_view:
                brush.text(
                    (size[0] / 2, size[1] / 2), self.__m_message or "No network yet",
                    fill=T.MUTED, font=self.__m_font(14), anchor="mm", align="center",
                )
            else:
                logical = (wide / self.__m_scale, high / self.__m_scale)
                self.__m_arrange(*logical)
                self.__m_paint_links(brush)
                self.__m_paint_nodes(brush)
                self.__m_paint_labels(brush)
            small = picture.resize((wide, high), self.__m_image.Resampling.LANCZOS)
            self.__m_shown = self.__m_photo(small)
            self.m_widget.delete("all")
            self.m_widget.create_image(0, 0, image=self.__m_shown, anchor="nw")
            return True
        except Exception as exc:
            AppLog.s_Failed(exc)
            self.m_widget.create_text(20, 20, anchor="w", fill=T.DANGER, text=str(exc))
            return False
        finally:
            self.__m_pending = False

    def __m_focus(self) -> tuple[set[int], tuple[int, ...] | None]:
        """Return the neuron ids to highlight and the highlighted link."""
        try:
            item = self.__m_hover or self.__m_picked
            if item is None:
                return set(), None
            return (set(), item) if len(item) == 2 else (set(item), None)
        except Exception as exc:
            return AppLog.s_Handled(exc, (set(), None))
        finally:
            pass

    def __m_paint_links(self, brush: Any) -> bool:
        """Weak links first and faint, strong ones last; a focus dims everything else."""
        try:
            links = sorted(self.__m_view["links"], key=lambda link: abs(link["weight"]))
            strongest = max([abs(link["weight"]) for link in links] + [1e-9])
            useful = Network_Useful(self.__m_view)
            nodes, single = self.__m_focus()
            grow = self.__m_scale * self.SHARP
            for link in links:
                source, target = link["source"], link["target"]
                strength = abs(link["weight"]) / strongest
                alpha = int(70 + 170 * strength) if target in useful else 45
                if nodes or single:
                    hit = (source, target) == single or bool({source, target} & nodes)
                    alpha = 255 if hit else 34
                elif link["back"] and source != target:
                    alpha = int(0.6 * alpha)
                colour = (*(self.UP if link["weight"] >= 0 else self.DOWN), alpha)
                width = max(1, round((1.0 + 3.6 * strength) * grow))
                start, end = self.__m_places[source], self.__m_places[target]
                if source == target:
                    x, y, r = end[0] * grow, (end[1] - 17.0) * grow, 11.0 * grow
                    for piece in range(0, 360, 40):
                        brush.arc((x - r, y - r, x + r, y + r), piece, piece + 24, colour, width)
                    continue
                curve = Network_Curve(
                    start, end, link["back"], (source, target) in self.__m_within
                )
                points = [(x * grow, y * grow) for x, y in curve]
                if link["back"]:
                    for piece in range(0, len(points) - 1, 2):
                        brush.line(points[piece : piece + 2], fill=colour, width=width)
                else:
                    brush.line(points, fill=colour, width=width, joint="curve")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_paint_nodes(self, brush: Any) -> bool:
        """Draw neurons with names; those without any effect stay dark."""
        try:
            useful = Network_Useful(self.__m_view)
            nodes, _ = self.__m_focus()
            near = set(nodes)
            for link in self.__m_view["links"]:
                if {link["source"], link["target"]} & nodes:
                    near |= {link["source"], link["target"]}
            bands, names = Network_Names(N.OUTPUT_COUNT)
            grow = self.__m_scale * self.SHARP
            plain, strong = self.__m_font(11.5), self.__m_font(13, True)
            for node in self.__m_view["nodes"]:
                key = node["id"]
                x, y = (value * grow for value in self.__m_places[key])
                alive = key in useful
                faded = bool(nodes) and key not in near
                decides = 0 <= key < N.BAND_FIRST  # open and the kinds of voice
                r = (6.0, 8.0, 9.0, 11.0)[
                    3 if key == N.OPEN else 2 if decides else int(key >= N.OUTPUT_COUNT)
                ] * grow
                ring = T.SUCCESS if decides else T.ACCENT_LIGHT if key > 0 else T.CYAN
                if not alive or faded:
                    ring = T.BORDER if faded else T.DIM
                if (key,) in (self.__m_picked, self.__m_hover):
                    halo = r + 5.0 * grow
                    brush.ellipse((x - halo, y - halo, x + halo, y + halo), fill=(94, 114, 228, 90))
                if node.get("gated"):  # a ring around neurons with gates
                    wide = r + 3.4 * grow
                    brush.ellipse(
                        (x - wide, y - wide, x + wide, y + wide), outline=ring,
                        width=max(1, round(1.3 * grow)),
                    )
                brush.ellipse((x - r, y - r, x + r, y + r), fill=ring)
                inner = r - 2.2 * grow
                core = T.PANEL if key < N.OUTPUT_COUNT and key != N.OPEN else ring
                brush.ellipse((x - inner, y - inner, x + inner, y + inner), fill=core)
                shade = T.TEXT if alive and not faded else T.DIM
                gap = r + 8.0 * grow
                if key < 0:
                    text = node.get("name") or bands[-key - 1]
                    brush.text((x - gap, y), text, shade, plain, "rm")
                elif key < N.OUTPUT_COUNT:
                    font = strong if decides else plain
                    brush.text((x + gap, y), names[key], shade, font, "lm")
                elif (node.get("name") or node["memory"]) and alive and not faded:
                    text = node.get("name") or f"{node['memory']:.0f} ms"
                    brush.text((x, y + r + 9.0 * grow), text, T.MUTED, self.__m_font(10), "mm")
            if self.__m_drag is not None and self.m_editable and not self.m_moving:
                self.__m_paint_new_link(brush, self.__m_drag, grow)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_paint_labels(self, brush: Any) -> bool:
        """Write weight and delay on the links of the clicked neuron, or on the clicked link."""
        try:
            item = self.__m_picked
            if item is None or self.__m_hover not in (None, item):
                return False
            links = [link for link in self.__m_view["links"] if (
                item[0] in (link["source"], link["target"]) if len(item) == 1
                else (link["source"], link["target"]) == item
            )]
            links.sort(key=lambda link: -abs(link["weight"]))  # the strongest choose first
            grow, font, lines = self.__m_scale * self.SHARP, self.__m_font(10, True), []
            for link in links:
                ends = link["source"], link["target"]
                start, end = (self.__m_places[key] for key in ends)
                lines.append([(end[0], end[1] - self.LOOP)] if ends[0] == ends[1] else
                             Network_Curve(start, end, link["back"], ends in self.__m_within))
            texts = [Network_Label(link) for link in links]
            sizes = [(brush.textlength(text, font=font) / grow + 8.0, 15.0) for text in texts]
            neurons = [self.__m_places[node["id"]] for node in self.__m_view["nodes"]]
            picked = item[0] if len(item) == 1 else None
            spots = Network_Label_Places(links, lines, picked, sizes, neurons)
            for link, text, (x, y), (wide, high) in reversed(
                list(zip(links, texts, spots, sizes, strict=True))
            ):
                box = [value * grow for value in (
                    x - wide / 2, y - high / 2, x + wide / 2, y + high / 2)]
                pushes = link["weight"] or sum(link.get("gates", ()))
                colour = self.UP if pushes >= 0 else self.DOWN
                brush.rounded_rectangle(box, 4.0 * grow, fill=T.PANEL, outline=T.BORDER)
                brush.text((x * grow, y * grow), text, colour, font, "mm")
            return bool(links)
        except Exception:
            raise
        finally:
            pass

    def __m_paint_new_link(
        self, brush: Any, drag: tuple[int, float, float], grow: float
    ) -> bool:
        """Show the link being pulled from a neuron."""
        try:
            key, x, y = drag
            start = self.__m_places[key]
            brush.line(
                [(start[0] * grow, start[1] * grow), (x * grow, y * grow)],
                fill=T.SUCCESS, width=int(2.5 * grow),
            )
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_find(self, event: Any) -> tuple[int, ...] | None:
        """Return the neuron or link under the mouse."""
        try:
            if not self.__m_view:
                return None
            x, y = event.x / self.__m_scale, event.y / self.__m_scale
            for key, (left, top) in self.__m_places.items():
                if (left - x) ** 2 + (top - y) ** 2 <= self.REACH**2:
                    return (key,)
            best, found = 6.0**2, None
            for link in self.__m_view["links"]:
                start, end = self.__m_places[link["source"]], self.__m_places[link["target"]]
                if link["source"] == link["target"]:
                    points = [(end[0], end[1] - 28.0)]
                else:
                    within = (link["source"], link["target"]) in self.__m_within
                    points = Network_Curve(start, end, link["back"], within)
                for px, py in points:
                    away = (px - x) ** 2 + (py - y) ** 2
                    limit = best if len(points) > 1 else 10.0**2
                    if away < limit:
                        best, found = min(away, best), (link["source"], link["target"])
            return found
        except Exception as exc:
            return AppLog.s_Handled(exc, None)
        finally:
            pass

    def __m_resized(self, event: Any) -> bool:
        """Draw again in the new size."""
        try:
            return self.__m_schedule() if event.width else False
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_moving(self, event: Any) -> bool:
        """Highlight what is under the mouse."""
        try:
            item = self.__m_find(event)
            if item != self.__m_hover:
                self.__m_hover = item
                self.m_widget.configure(cursor="hand2" if item else "")
                self.m_on_hover(item)
                self.__m_schedule()
            return item is not None
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_left(self, event: Any) -> bool:
        """Remove the highlight."""
        try:
            del event
            self.__m_hover = None
            self.m_on_hover(None)
            return self.__m_schedule()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_pressed(self, event: Any) -> bool:
        """Select, and be ready to pull a link."""
        try:
            item = self.__m_find(event)
            self.__m_picked = item
            self.m_on_pick(item)
            if item is not None and len(item) == 1:
                self.__m_drag = (item[0], event.x / self.__m_scale, event.y / self.__m_scale)
            return self.__m_schedule()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_dragging(self, event: Any) -> bool:
        """Pull a new link while editing; with Shift, "Move" or only viewing move the neuron."""
        try:
            if self.__m_drag is None:
                return False
            key = self.__m_drag[0]
            x, y = event.x / self.__m_scale, event.y / self.__m_scale
            if self.m_moving or event.state & 0x1 or not self.m_editable:
                wide = self.m_widget.winfo_width() / self.__m_scale
                high = self.m_widget.winfo_height() / self.__m_scale
                x = min(wide - self.EDGE, max(self.EDGE, x))
                y = min(high - self.EDGE, max(self.EDGE, y))
                self.__m_moved[key] = (x / wide, y / high)
            else:
                self.__m_drag = (key, x, y)
                self.__m_hover = self.__m_find(event)
            return self.__m_schedule()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_released(self, event: Any) -> bool:
        """Finish a link when it ends on another neuron."""
        try:
            drag, self.__m_drag = self.__m_drag, None
            item = self.__m_find(event)
            if self.m_moving or event.state & 0x1:
                self.m_on_moved()
            elif (
                self.m_editable and drag is not None and item is not None and len(item) == 1
                and item[0] != drag[0]
            ):
                self.m_on_connect(drag[0], item[0])
            return self.__m_schedule()
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
