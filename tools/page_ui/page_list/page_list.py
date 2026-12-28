"""A list with columns, used like tkinter's Treeview."""

from typing import Any

from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_event import PageEvent
from tools.page_ui.page_fonts import PageFonts
from tools.page_ui.page_style import PageStyle
from tools.page_ui.page_surface import PageSurface
from tools.page_ui.page_widget import PageWidget


class PageList(PageWidget):
    """Lines have a name (iid), texts and tags; one of them can be selected."""

    LOOK: dict[str, Any] = {
        "columns": (), "displaycolumns": None, "height": 10, "style": "Treeview",
        "yscrollcommand": None,
    }
    CLIPS: bool = True
    SIDE: int = 4  # pixels before a text
    LEAST: int = 20  # width of a column without another limit
    SELECTED: str = "<<TreeviewSelect>>"

    def __init__(self, parent: Any, **options: Any) -> None:
        """Build an empty list."""
        try:
            super().__init__(parent, **options)
            self.m_heads: dict[str, dict[str, Any]] = {
                str(name): {"text": "", "width": 200, "minwidth": self.LEAST, "stretch": True}
                for name in self.m_options["columns"]}
            self.m_tags: dict[str, Any] = {}
            self.m_names: list[str] = []
            self.m_lines: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {}
            self.m_chosen: tuple[str, ...] = ()
            self.m_first: int = 0
            self.m_told: tuple[float, float] = (-1.0, -1.0)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageList: {exc}") from exc
        finally:
            pass

    def m_shown(self) -> list[str]:
        """Return the columns that are seen."""
        try:
            return [str(name) for name in (
                self.m_options["displaycolumns"] or self.m_options["columns"])]
        except Exception:
            raise
        finally:
            pass

    def m_natural(self) -> tuple[float, float]:
        """Ask for the columns as they are set, and the wanted number of lines."""
        try:
            wide = sum(self.m_heads[name]["width"] for name in self.m_shown())
            return wide, self.m_top() + self.m_options["height"] * self.m_line()
        except Exception:
            raise
        finally:
            pass

    def m_line(self) -> int:
        """Return how high a line is, in pixels."""
        try:
            return int(PageStyle.s_Get(self.m_options["style"], "rowheight", 20))
        except Exception:
            raise
        finally:
            pass

    def m_top(self) -> int:
        """Return how high the line with the titles is."""
        try:
            size = abs(PageStyle.s_Get(self.m_head_style(), "font", ("", 12))[1])
            return PageFonts.s_Line(size) + 2 * self.SIDE
        except Exception:
            raise
        finally:
            pass

    def m_head_style(self) -> str:
        """Return the name of the titles' style."""
        try:
            return f"{self.m_options['style']}.Heading"
        except Exception:
            raise
        finally:
            pass

    def m_room(self) -> int:
        """Return how many whole lines are seen."""
        try:
            return max(1, (self.m_box[3] - self.m_top()) // self.m_line())
        except Exception:
            raise
        finally:
            pass

    def m_put(self, box: tuple[int, int, int, int], surface: PageSurface) -> bool:
        """With another height another part is seen."""
        try:
            super().m_put(box, surface)
            return self.m_move(self.m_first)
        except Exception:
            raise
        finally:
            pass

    def m_widths(self) -> list[int]:
        """Return how wide the columns are now: some take what is left, or give way."""
        try:
            names = self.m_shown()
            widths = [float(self.m_heads[name]["width"]) for name in names]
            free = [place for place, name in enumerate(names) if self.m_heads[name]["stretch"]]
            more = self.m_box[2] - sum(widths)
            for place in free:
                least = self.m_heads[names[place]]["minwidth"]
                widths[place] = max(least, widths[place] + more / len(free))
            return [round(wide) for wide in widths]
        except Exception:
            raise
        finally:
            pass

    def m_draw(self, brush: PageBrush) -> bool:
        """Draw the titles and the lines that are seen."""
        try:
            style, widths, line = self.m_options["style"], self.m_widths(), self.m_line()
            brush.m_box(0, 0, *self.m_box[2:], PageStyle.s_Get(style, "background", "gray17"))
            head = PageStyle.s_Get(self.m_head_style(), "foreground", "gray90")
            self.m_write(brush, [self.m_heads[name]["text"] for name in self.m_shown()], widths,
                         self.m_head_style(), (0, self.m_top()), head)
            columns = list(map(str, self.m_options["columns"]))
            order = [columns.index(name) for name in self.m_shown()]
            chosen = PageStyle.s_Get(style, "selected", ("gray50", "gray100"))
            for place, name in enumerate(
                self.m_names[self.m_first:self.m_first + self.m_room() + 1]
            ):
                texts, tags = self.m_lines[name]
                top = self.m_top() + place * line
                tone = PageStyle.s_Get(style, "foreground", "gray90")
                for tag in tags:
                    tone = self.m_tags.get(tag, tone)
                if name in self.m_chosen:
                    brush.m_box(0, top, self.m_box[2], line, chosen[0])
                    tone = chosen[1]
                self.m_write(brush, [texts[at] if at < len(texts) else "" for at in order], widths,
                             style, (top, line), tone)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_write(
        self, brush: PageBrush, texts: list[str], widths: list[int], style: str,
        place: tuple[int, int], colour: Any,
    ) -> bool:
        """Write the texts of one line, cut where a column ends."""
        try:
            font = PageStyle.s_Get(style, "font", ("Segoe UI", 12))
            file, size = PageFonts.s_File((*font, "")), abs(font[1])
            top, left = place[0] + (place[1] - PageFonts.s_Line(size)) // 2, 0
            for text, wide in zip(texts, widths, strict=True):
                short = brush.m_fonts.m_shorten(text, file, size, wide - self.SIDE)
                brush.m_text(left + self.SIDE, top, short, colour, file, size)
                left += wide
            return True
        except Exception:
            raise
        finally:
            pass

    def m_identify_row(self, y: float) -> str:
        """Return the name of the line at this height, "" when there is none."""
        try:
            if y < self.m_top():
                return ""
            place = self.m_first + int((y - self.m_top()) // self.m_line())
            return self.m_names[place] if place < len(self.m_names) else ""
        except Exception:
            raise
        finally:
            pass

    def m_mouse(self, kind: str, event: PageEvent) -> bool:
        """Select a line, or move by the wheel."""
        try:
            if kind == "wheel":
                return self.m_move(self.m_first - event.delta)
            if kind != "press" or event.y < self.m_top():
                return False
            place = self.m_first + (event.y - self.m_top()) // self.m_line()
            return place < len(self.m_names) and self.m_selection_set(self.m_names[place])
        except Exception:
            raise
        finally:
            pass

    def m_move(self, first: int) -> bool:
        """Show the lines from this one on, and tell the bar."""
        try:
            first = max(0, min(first, len(self.m_names) - self.m_room()))
            if first != self.m_first:
                self.m_first = first
                self.m_redraw()
            part, tell = self.m_yview(), self.m_options["yscrollcommand"]
            if part != self.m_told and tell is not None and self.m_seen:
                self.m_told = part
                self.m_after_idle(lambda: tell(str(part[0]), str(part[1])))
            return True
        except Exception:
            raise
        finally:
            pass

    def m_yview(self, *move: Any) -> tuple[float, float]:
        """Return which part is seen; ("moveto", share) shows another one first."""
        try:
            if move and move[0] == "moveto":
                self.m_move(round(float(move[1]) * len(self.m_names)))
            count = len(self.m_names)
            if not count:
                return 0.0, 1.0
            return self.m_first / count, min(1.0, (self.m_first + self.m_room()) / count)
        except Exception:
            raise
        finally:
            pass

    def m_yview_moveto(self, share: float) -> bool:
        """Show the part that begins at a share of the list."""
        try:
            return bool(self.m_yview("moveto", share))
        except Exception:
            raise
        finally:
            pass

    def m_heading(self, name: str, **options: Any) -> bool:
        """Set the title of a column."""
        try:
            if all(self.m_heads[name].get(key) == value for key, value in options.items()):
                return False
            self.m_heads[name].update(options)
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    m_column = m_heading

    def m_tag_configure(self, tag: str, foreground: Any) -> bool:
        """Set the colour of lines with a tag."""
        try:
            self.m_tags[tag] = foreground
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_insert(
        self, _: str, place: Any, iid: str, values: Any = (), tags: Any = ()
    ) -> str:
        """Add a line at a place or at the "end"."""
        try:
            self.m_names.insert(len(self.m_names) if place == "end" else int(place), iid)
            self.m_lines[iid] = tuple(map(str, values)), tuple(tags)
            self.m_move(self.m_first)
            self.m_redraw()
            return iid
        except Exception:
            raise
        finally:
            pass

    def m_item(self, name: str, option: str = "", **options: Any) -> Any:
        """Change the texts and tags of a line, or return them."""
        try:
            texts, tags = self.m_lines[name]
            if not options:
                known = {"values": texts, "tags": tags}
                return known[option] if option else known
            self.m_lines[name] = (tuple(map(str, options.get("values", texts))),
                                  tuple(options.get("tags", tags)))
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_delete(self, *names: str) -> bool:
        """Remove lines."""
        try:
            gone = set(names)
            self.m_names = [name for name in self.m_names if name not in gone]
            for name in gone:
                self.m_lines.pop(name, None)
            if gone & set(self.m_chosen):
                self.m_selection_set(*(name for name in self.m_chosen if name not in gone))
            self.m_move(self.m_first)
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_get_children(self) -> tuple[str, ...]:
        """Return the names of all lines."""
        try:
            return tuple(self.m_names)
        except Exception:
            raise
        finally:
            pass

    def m_exists(self, name: str) -> bool:
        """Return whether there is such a line."""
        try:
            return name in self.m_lines
        except Exception:
            raise
        finally:
            pass

    def m_selection(self) -> tuple[str, ...]:
        """Return the selected lines."""
        try:
            return self.m_chosen
        except Exception:
            raise
        finally:
            pass

    def m_selection_set(self, *names: Any) -> bool:
        """Select other lines; the page learns of it, as with tkinter."""
        try:
            wanted = tuple(names[0]) if names and isinstance(names[0], (tuple, list)) else names
            if wanted != self.m_chosen:
                self.m_chosen = wanted
                self.m_after_idle(lambda: self.m_event_generate(self.SELECTED))
            return self.m_redraw()
        except Exception:
            raise
        finally:
            pass

    def m_see(self, name: str) -> bool:
        """Move until a line is seen."""
        try:
            place = self.m_names.index(name)
            if place < self.m_first:
                return self.m_move(place)
            return self.m_move(max(self.m_first, place - self.m_room() + 1))
        except Exception:
            raise
        finally:
            pass
