"""A part of a page that has a place and can hold others."""

from typing import Any

from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_event import PageEvent
from tools.page_ui.page_grid import PageGrid
from tools.page_ui.page_part import PagePart
from tools.page_ui.page_surface import PageSurface


class PageWidget(PagePart):
    """A box in the tree of a page. It has a grid for those inside, as in tkinter; places and
    sizes of boxes are in pixels of the window.
    """

    CLIPS: bool = False  # whether it has a drawing of its own

    def m_columnconfigure(self, places: Any, **rules: Any) -> bool:
        """Set the rules of columns."""
        try:
            for place in places if isinstance(places, (tuple, list, range)) else (places,):
                self.m_columns.setdefault(int(place), {}).update(rules)
            return bool(self.m_window.m_ask_arrange())
        except Exception:
            raise
        finally:
            pass

    def m_rowconfigure(self, places: Any, **rules: Any) -> bool:
        """Set the rules of rows."""
        try:
            for place in places if isinstance(places, (tuple, list, range)) else (places,):
                self.m_rows.setdefault(int(place), {}).update(rules)
            return bool(self.m_window.m_ask_arrange())
        except Exception:
            raise
        finally:
            pass

    m_grid_columnconfigure = m_columnconfigure
    m_grid_rowconfigure = m_rowconfigure

    def m_grid_info(self) -> dict[str, Any]:
        """Return where it is in the grid; empty while it is taken away."""
        try:
            return dict(self.m_spot) if self.m_way == "grid" else {}
        except Exception:
            raise
        finally:
            pass

    def m_winfo_manager(self) -> str:
        """Return "grid" or "place", or an empty text while it has no place."""
        try:
            return self.m_way
        except Exception:
            raise
        finally:
            pass

    def m_grid_propagate(self, follows: bool) -> bool:
        """Say whether its size follows its contents."""
        try:
            self.m_keeps = not follows
            return follows
        except Exception:
            raise
        finally:
            pass

    def m_grid(self, **spot: Any) -> bool:
        """Put it into the grid of its parent, where it was last or somewhere else."""
        try:
            known = self.m_spot if self.m_way != "place" else {}
            wanted = {"row": 0, "column": 0, "rowspan": 1, "columnspan": 1, "sticky": "",
                      "padx": 0, "pady": 0, **known, **spot}
            if self.m_way == "grid" and wanted == self.m_spot:
                return False
            self.m_spot, self.m_way = wanted, "grid"
            return bool(self.m_window.m_ask_arrange())
        except Exception:
            raise
        finally:
            pass

    def m_grid_remove(self) -> bool:
        """Take it away; grid without options brings it back."""
        try:
            if not self.m_way:
                return False
            self.m_way = ""
            return bool(self.m_window.m_ask_arrange())
        except Exception:
            raise
        finally:
            pass

    def m_grid_forget(self) -> bool:
        """Take it away and forget where it was."""
        try:
            self.m_spot = {}
            return self.m_grid_remove()
        except Exception:
            raise
        finally:
            pass

    m_place_forget = m_grid_forget

    def m_place(self, **spot: Any) -> bool:
        """Put it at a share of its parent's size."""
        try:
            if self.m_way == "place" and spot == self.m_spot:
                return False
            self.m_spot, self.m_way = spot, "place"
            return bool(self.m_window.m_ask_arrange())
        except Exception:
            raise
        finally:
            pass

    def m_natural(self) -> tuple[float, float]:
        """Return the size it needs for itself, in pixels."""
        try:
            return (self.m_px(self.m_options.get("width", 0)),
                    self.m_px(self.m_options.get("height", 0)))
        except Exception:
            raise
        finally:
            pass

    def m_parts(self, across: bool) -> list[tuple[int, int, float]]:
        """Return what those in its grid need, in columns or in rows."""
        try:
            names = ("column", "columnspan", "padx") if across else ("row", "rowspan", "pady")
            parts = []
            for child in self.m_children:
                if child.m_way == "grid":
                    pads = PageGrid.s_Pads(child.m_spot[names[2]])
                    parts.append((int(child.m_spot[names[0]]), int(child.m_spot[names[1]]),
                                  child.m_need()[not across] + sum(map(self.m_px, pads))))
            return parts
        except Exception:
            raise
        finally:
            pass

    def m_rules(self, across: bool) -> dict[int, dict[str, Any]]:
        """Return the rules of columns or rows, in pixels."""
        try:
            rules = self.m_columns if across else self.m_rows
            return {place: {**rule, "minsize": self.m_px(rule.get("minsize", 0))}
                    for place, rule in rules.items()}
        except Exception:
            raise
        finally:
            pass

    def m_need(self) -> tuple[float, float]:
        """Return the size it asks for, worked out once in every round."""
        try:
            if self.m_needed[0] != self.m_window.m_round:
                if self.m_keeps or not any(child.m_way == "grid" for child in self.m_children):
                    need = self.m_natural()
                else:
                    wide, high = (sum(PageGrid.s_Sizes(self.m_parts(across), self.m_rules(across)))
                                  for across in (True, False))
                    need = wide, high
                self.m_needed = (self.m_window.m_round, need)
            return self.m_needed[1]
        except Exception:
            raise
        finally:
            pass

    def m_put(self, box: tuple[int, int, int, int], surface: PageSurface) -> bool:
        """Take a place in the window, and give those inside theirs."""
        try:
            before, self.m_box, self.m_surface = self.m_box, box, surface
            shown, self.m_seen = self.m_seen, True
            if self.CLIPS:
                self.m_own = self.m_own or self.m_window.m_surface_new()
                self.m_own.m_fit(self.m_cut(box, surface.m_box()))
                self.m_own.m_show(True)
                self.m_surface = self.m_own
            if not self.m_node:
                self.m_node = self.m_surface.m_node()
                self.m_redraw()
            elif not shown:
                self.m_window.m_library.configure_item(self.m_node, show=True)
            if before != box:
                self.m_redraw()
            if before[2:] != box[2:] or not shown:
                self.m_window.m_note(self, "<Configure>", PageEvent(
                    self, box[0], box[1], box[2], box[3]))
            return self.m_put_children(box, self.m_surface)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Cut(box: tuple[int, int, int, int], limit: tuple[int, int, int, int]) -> tuple[
        int, int, int, int
    ]:
        """Return the part of a box that is inside another one."""
        try:
            left, top = max(box[0], limit[0]), max(box[1], limit[1])
            return (left, top, max(1, min(box[0] + box[2], limit[0] + limit[2]) - left),
                    max(1, min(box[1] + box[3], limit[1] + limit[3]) - top))
        except Exception:
            raise
        finally:
            pass

    m_cut = s_Cut

    def m_put_children(self, box: tuple[int, int, int, int], surface: PageSurface) -> bool:
        """Share a box out among those inside."""
        try:
            left, top, wide, high = box
            edges = [
                PageGrid.s_Edges(PageGrid.s_Sizes(self.m_parts(across), self.m_rules(across)),
                                 self.m_rules(across), room)
                for across, room in ((True, wide), (False, high))]
            for child in list(self.m_children):
                if child.m_way == "grid":
                    child.m_put(self.__m_cell(child, edges, (left, top)), surface)
                elif child.m_way == "place":
                    spot, need = child.m_spot, child.m_need()
                    size = [round(spot[share] * room if share in spot else least)
                            for share, room, least in (("relwidth", wide, need[0]),
                                                       ("relheight", high, need[1]))]
                    half = 0.5 if spot.get("anchor") == "center" else 0.0
                    x = left + int(spot.get("relx", 0) * wide - half * size[0])
                    y = top + int(spot.get("rely", 0) * high - half * size[1])
                    child.m_put((x, y, size[0], size[1]), surface)
                else:
                    child.m_hide()
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_cell(
        self, child: "PageWidget", edges: list[list[int]], corner: tuple[int, int]
    ) -> tuple[int, int, int, int]:
        """Return the box of one inside its cell."""
        try:
            spot, need, found = child.m_spot, child.m_need(), []
            for across, names in enumerate((("column", "columnspan", "padx", "w", "e"),
                                            ("row", "rowspan", "pady", "n", "s"))):
                first, last = map(self.m_px, PageGrid.s_Pads(spot[names[2]]))
                begin = edges[across][int(spot[names[0]])]
                end = edges[across][int(spot[names[0]]) + int(spot[names[1]])]
                ends = names[3] in spot["sticky"], names[4] in spot["sticky"]
                room = max(1.0, end - begin - first - last)
                start = corner[across] + begin + first
                found.append(PageGrid.s_Fit(start, room, need[across], ends))
            return found[0][0], found[1][0], found[0][1], found[1][1]
        except Exception:
            raise
        finally:
            pass

    def m_hide(self) -> bool:
        """Leave the window, with all inside."""
        try:
            if not self.m_seen:
                return False
            self.m_seen = False
            if self.m_node:
                self.m_window.m_library.configure_item(self.m_node, show=False)
            if self.m_own is not None:
                self.m_own.m_show(False)
            for child in self.m_children:
                child.m_hide()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_paint(self) -> bool:
        """Draw it again."""
        try:
            if not self.m_node or self.m_surface is None or not self.m_alive:
                return False
            ui, corner = self.m_window.m_library, self.m_surface.m_corner()
            ui.delete_item(self.m_node, children_only=True)
            return self.m_draw(PageBrush(ui, self.m_window.m_fonts, self.m_node, (
                self.m_box[0] - corner[0], self.m_box[1] - corner[1])))
        except Exception:
            raise
        finally:
            pass

    def m_draw(self, brush: PageBrush) -> bool:
        """Draw it, seen from its upper left corner."""
        try:
            return brush.m_node != 0
        except Exception:
            raise
        finally:
            pass

    def m_renew(self) -> bool:
        """The window is made anew, for example in another size: draw into the new one."""
        try:
            self.m_node, self.m_own, self.m_seen = 0, None, False
            for child in self.m_children:
                child.m_renew()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_destroy(self) -> bool:
        """Leave the page for good."""
        try:
            for child in list(self.m_children):
                child.m_destroy()
            self.m_hide()
            self.m_alive, self.m_way = False, ""
            if self.m_node and self.m_own is None:
                self.m_window.m_library.delete_item(self.m_node)
            if self.m_own is not None:
                self.m_own.m_remove()
            self.m_node, self.m_own = 0, None
            self.m_window.m_forget(self)
            if self in self.m_parent.m_children:
                self.m_parent.m_children.remove(self)
            return bool(self.m_window.m_ask_arrange())
        except Exception:
            raise
        finally:
            pass

    def m_winfo_reqwidth(self) -> int:
        """Return how wide it wants to be."""
        try:
            return round(self.m_need()[0])
        except Exception:
            raise
        finally:
            pass

    def m_winfo_reqheight(self) -> int:
        """Return how high it wants to be."""
        try:
            return round(self.m_need()[1])
        except Exception:
            raise
        finally:
            pass
