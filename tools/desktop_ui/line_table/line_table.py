"""A long list of which one line is picked."""

from collections.abc import Callable
from typing import Any

from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.vad_training.pick_list import PickList
from tools.vad_training.torch_module_host import TorchModuleHost

Line = tuple[str, tuple[str, ...], str]


class LineTable:
    """Takes the lines of PickList: (key, texts, tone); a key that begins with HEAD is a heading.

    Only what changed is changed, so the place in a long list stays. Only visible lines are drawn.
    """

    def __init__(
        self, parent: int | str, columns: tuple[tuple[str, int], ...],
        on_pick: Callable[[str], Any], theme: DesktopTheme,
    ) -> None:
        """Build the list; columns are (title, width at 100 %), the first one stretches."""
        try:
            ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_ui: Any = ui
            self.__m_on_pick: Callable[[str], Any] = on_pick
            self.__m_lines: list[Line] = []
            self.__m_cells: dict[str, list[int]] = {}
            self.m_picked: str = ""
            self.__m_tones: dict[str, tuple[int, int, int, int]] = {
                tone: DesktopTheme.s_Colour(colour) for tone, colour in PickList.TONES.items()}
            self.__m_tones[""] = DesktopTheme.s_Colour("TEXT")
            self.__m_looks: dict[str, int] = {}
            for tone, colour in self.__m_tones.items():
                with ui.theme() as look, ui.theme_component(ui.mvAll):
                    ui.add_theme_color(ui.mvThemeCol_Text, colour)
                self.__m_looks[tone] = look
            self.m_table: int = ui.add_table(
                parent=parent, header_row=True, scrollY=True, clipper=True, height=-1,
                policy=ui.mvTable_SizingFixedFit,
            )
            ui.bind_item_theme(self.m_table, theme.m_style(
                {"Text": "MUTED", "TableHeaderBg": ""},
                {"CellPadding": (4, 5), "FramePadding": (0, 0)}))
            for place, (title, width) in enumerate(columns):
                ui.add_table_column(
                    parent=self.m_table, label=title, width_stretch=not place,
                    width_fixed=bool(place), init_width_or_weight=theme.m_px(width) if place else 1,
                )
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize LineTable: {exc}") from exc
        finally:
            pass

    def __m_paint(self, line: Line) -> bool:
        """Put the texts into the cells of a line."""
        try:
            key, texts, tone = line
            first, *others = self.__m_cells[key]
            self.__m_ui.configure_item(first, label=f"{texts[0]}##{key}")
            for cell, text in zip(others, texts[1:], strict=True):
                self.__m_ui.set_value(cell, text)
            return bool(tone)
        except Exception:
            raise
        finally:
            pass

    def __m_build(self, lines: list[Line]) -> bool:
        """Make all lines anew."""
        try:
            ui = self.__m_ui
            ui.delete_item(self.m_table, children_only=True, slot=1)
            self.__m_cells = {}
            for key, texts, _ in lines:
                with ui.table_row(parent=self.m_table):
                    first = ui.add_selectable(
                        label=key, span_columns=True, user_data=key,
                        callback=lambda _sender, _value, key: self.m_pick(key))
                    self.__m_cells[key] = [first, *(ui.add_text("") for _ in texts[1:])]
            return True
        except Exception:
            raise
        finally:
            pass

    def m_show(self, lines: list[Line], picked: str = "") -> bool:
        """Show the lines and mark the picked one; returns whether anything changed."""
        try:
            before = self.__m_lines
            if lines == before and picked == self.m_picked:
                return False
            same = [line[0] for line in lines] == [line[0] for line in before]
            if not same:
                self.__m_build(lines)
            for place, line in enumerate(lines):
                if not same or line != before[place]:
                    self.__m_paint(line)
            self.__m_lines, self.m_picked = list(lines), picked
            return self.__m_mark()
        except Exception as exc:
            raise RuntimeError(f"the list cannot be shown: {exc}") from exc
        finally:
            pass

    def __m_mark(self) -> bool:
        """Mark the picked line only; its own colour could not be read on the mark."""
        try:
            for key, _, tone in self.__m_lines:
                first, *others = self.__m_cells[key]
                tone = "" if key == self.m_picked or tone not in self.__m_looks else tone
                self.__m_ui.set_value(first, key == self.m_picked)
                self.__m_ui.bind_item_theme(first, self.__m_looks[tone])
                for cell in others:
                    self.__m_ui.configure_item(cell, color=self.__m_tones[tone])
            return bool(self.m_picked)
        except Exception:
            raise
        finally:
            pass

    def m_pick(self, key: str) -> bool:
        """Pick a line; headings and the picked line itself change nothing."""
        try:
            chosen = key in self.__m_cells and key != self.m_picked and (
                not key.startswith(PickList.HEAD))
            if chosen:
                self.m_picked = key
            self.__m_mark()
            if chosen:
                self.__m_on_pick(key)
            return chosen
        except Exception:
            raise
        finally:
            pass
