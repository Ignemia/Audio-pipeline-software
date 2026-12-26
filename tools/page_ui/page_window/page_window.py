"""The window that the pages are in, used like customtkinter's CTk."""

from collections.abc import Callable
from typing import Any

from tools.desktop_ui.desktop_loop import DesktopLoop
from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.quiet_start import QuietStart
from tools.page_ui.page_brush import PageBrush
from tools.page_ui.page_clock import PageClock
from tools.page_ui.page_colours import PageColours
from tools.page_ui.page_entry import PageEntry
from tools.page_ui.page_event import PageEvent
from tools.page_ui.page_fonts import PageFonts
from tools.page_ui.page_menu import PageMenu
from tools.page_ui.page_mouse import PageMouse
from tools.page_ui.page_pointer import PagePointer
from tools.page_ui.page_surface import PageSurface
from tools.page_ui.page_widget import PageWidget
from tools.vad_training.torch_module_host import TorchModuleHost


class PageWindow(PageWidget):
    """Between two pictures it deals with the mouse, the keys and the time, gives every part its
    place again when something changed, and draws only what looks different.
    """

    FONT: tuple[str, int] = ("Segoe UI", 13)
    FILES: Any = None  # PIL.ImageFont
    ROUNDS: int = 12  # until everything has its place
    KEYS: dict[str, str] = {"Z": "z", "Y": "y"}  # with Control
    PARTS: tuple[str, ...] = ("pages", "page_fields", "page_menu", "page_input", "page_textures")

    def __init__(self, **options: Any) -> None:
        """Nothing is seen before m_mainloop."""
        try:
            self.m_window: Any = self
            self.m_scale: float = QuietStart.s_SetAware()
            self.m_stale: dict[PageWidget, bool] = {}  # to be drawn again, in this order
            self.m_round: int = 0
            self.m_untidy: bool = True
            self.m_library: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.m_fonts: PageFonts = PageFonts(self.m_library, self.FILES)
            self.m_loop: DesktopLoop = DesktopLoop(self.m_look, problem=print)
            self.m_clock: PageClock = PageClock()
            self.m_mice: PageMouse = PageMouse(self)
            self.m_pointer: PagePointer = PagePointer(self.m_mice.m_answer)
            self.m_menu: PageMenu | None = None
            self.m_typing: PageEntry | None = None
            self.m_open: bool = False
            self.m_ground_surface: PageSurface | None = None
            self.m_fields, self.m_textures = self.PARTS[1], self.PARTS[4]
            self.m_words: str = ""
            self.m_icon: str = ""
            self.m_sizes: list[tuple[int, int]] = [(600, 500), (0, 0)]  # at the start, and least
            self.__m_looks: dict[tuple[str, int], int | str] = {}
            self.__m_notes: dict[PageWidget, tuple[str, PageEvent]] = {}
            super().__init__(self, **options)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PageWindow: {exc}") from exc
        finally:
            pass

    def m_ground(self) -> Any:
        """Return its colour."""
        try:
            return self.m_options.get("fg_color", "gray14")
        except Exception:
            raise
        finally:
            pass

    def m_title(self, words: str) -> bool:
        """Set the words in the title."""
        try:
            self.m_words = words
            return True
        except Exception:
            raise
        finally:
            pass

    def m_geometry(self, size: str) -> bool:
        """Set the size, written as "1440x900", at 100 %."""
        try:
            wide, high = map(int, size.split("x"))
            self.m_sizes[0] = (wide, high)
            return self.m_open and QuietStart.s_Resize(
                self.m_loop.m_handle, (self.m_px(wide), self.m_px(high)))
        except Exception:
            raise
        finally:
            pass

    def m_minsize(self, wide: int, high: int) -> bool:
        """Set the least size, at 100 %."""
        try:
            self.m_sizes[1] = (wide, high)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_iconbitmap(self, path: str) -> bool:
        """Set the picture in the title."""
        try:
            self.m_icon = path
            return True
        except Exception:
            raise
        finally:
            pass

    def m_mainloop(self) -> bool:
        """Show the window until it is closed."""
        try:
            self.m_loop.m_run(self.m_words, self.m_sizes[0], self.m_build, icon=self.m_icon,
                              least=self.m_sizes[1])
            self.m_open = False
            return True
        except Exception:
            raise
        finally:
            pass

    def m_destroy(self) -> bool:
        """Close the window."""
        try:
            return self.m_loop.m_stop()
        except Exception:
            raise
        finally:
            pass

    def m_winfo_id(self) -> int:
        """Return the number that Windows has for it."""
        try:
            return self.m_loop.m_handle
        except Exception:
            raise
        finally:
            pass

    def m_build(self) -> bool:
        """Make everything in Dear PyGui; also when the window came to another scale."""
        try:
            ui, self.m_scale = self.m_library, self.m_loop.m_theme.m_scale
            self.m_open = False
            self.m_renew()
            for name in self.PARTS:
                if ui.does_item_exist(name):
                    ui.delete_item(name)
            self.m_fonts.m_open()
            self.__m_looks.clear()
            ui.add_texture_registry(tag=self.PARTS[4])
            plain = {"no_title_bar": True, "no_move": True, "no_resize": True, "no_collapse": True,
                     "no_scrollbar": True, "no_scroll_with_mouse": True, "no_background": True,
                     "no_saved_settings": True, "pos": (0, 0)}
            ui.add_window(tag=self.PARTS[0], **plain)
            ui.set_primary_window(self.PARTS[0], True)
            ui.add_window(tag=self.PARTS[1], **plain)
            for name in self.PARTS[:2]:
                ui.bind_item_theme(name, self.m_bare())
            ui.add_viewport_drawlist(tag=self.PARTS[2], front=True)
            self.m_ground_surface = self.m_surface_new()
            self.m_listen()
            self.m_menu, self.m_open = None, True
            return self.m_ask_arrange()
        except Exception:
            raise
        finally:
            pass

    def m_bare(self) -> int | str:
        """Return a look without edges and room at them."""
        try:
            ui = self.m_library
            with ui.theme() as look, ui.theme_component(ui.mvAll):
                for name in ("WindowPadding", "ItemSpacing"):
                    ui.add_theme_style(getattr(ui, f"mvStyleVar_{name}"), 0, 0)
                for name in ("WindowBorderSize", "ChildBorderSize", "ChildRounding"):
                    ui.add_theme_style(getattr(ui, f"mvStyleVar_{name}"), 0)
                ui.add_theme_color(ui.mvThemeCol_ChildBg, (0, 0, 0, 0))
            return look
        except Exception:
            raise
        finally:
            pass

    def m_listen(self) -> bool:
        """Ask Dear PyGui for the mouse and the keys."""
        try:
            ui = self.m_library
            ui.add_handler_registry(tag=self.PARTS[3])
            for add, react in (
                (ui.add_mouse_click_handler, self.m_mice.m_press),
                (ui.add_mouse_release_handler, self.m_mice.m_release),
                (ui.add_mouse_wheel_handler, lambda delta: self.m_mice.m_wheel(round(delta))),
                (ui.add_key_press_handler, self.m_key),
                (ui.add_key_release_handler, lambda _: self.m_tell(self, "<KeyRelease>")),
            ):
                add(parent=self.PARTS[3], callback=self.__m_call(react))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_call(self, react: Callable[[Any], Any]) -> Callable[[Any, Any], Any]:
        """Return what Dear PyGui calls: the place of the mouse is brought up to date first."""
        try:
            def Call(_: Any, what: Any) -> Any:
                """Do it, and all that follows from it."""
                self.m_mice.m_move(*self.m_mouse_place())
                PageClock.s_Do(react, what)
                return self.m_settle()

            return Call
        except Exception:
            raise
        finally:
            pass

    def m_mouse_place(self) -> tuple[int, int]:
        """Return where the mouse is, in pixels from the corner of the contents."""
        try:
            x, y = self.m_library.get_mouse_pos(local=False)
            return int(max(-1.0, x)), int(max(-1.0, y))
        except Exception:
            raise
        finally:
            pass

    def m_key(self, key: int) -> bool:
        """A key was pressed."""
        try:
            ui = self.m_library
            if key in (ui.mvKey_Return, ui.mvKey_NumPadEnter):
                return self.m_typing is not None and self.m_typing.m_enter()
            if key == ui.mvKey_Escape:
                return self.m_open_menu(None)
            control, shift = (any(ui.is_key_down(getattr(ui, f"mvKey_{side}{name}"))
                                  for side in "LR") for name in ("Control", "Shift"))
            for name, letter in self.KEYS.items():
                if control and key == getattr(ui, f"mvKey_{name}"):
                    return self.m_tell(self, f"<Control-Shift-{letter.upper()}>" if shift else
                                       f"<Control-{letter}>")
            return False
        except Exception:
            raise
        finally:
            pass

    def m_tell(self, part: PageWidget, event: str, what: PageEvent | None = None) -> bool:
        """Call those who asked for an event: at the part itself, then at the window."""
        try:
            what = what or PageEvent(part)
            names = [event]
            if event.startswith("<ButtonRelease-"):
                names.append("<ButtonRelease>")
            calls = [call for one in dict.fromkeys((part, self)) for name in names
                     for call in one.m_binds.get(name, ())]
            for call in calls:
                PageClock.s_Do(call, what)
            return bool(calls)
        except Exception:
            raise
        finally:
            pass

    def m_note(self, part: PageWidget, event: str, what: PageEvent) -> bool:
        """Tell something when every part has its place."""
        try:
            if event in part.m_binds:
                self.__m_notes[part] = event, what
            return event in part.m_binds
        except Exception:
            raise
        finally:
            pass

    def m_later(self, wait: float, action: Callable[[], Any]) -> str:
        """Call something later."""
        try:
            return self.m_clock.m_later(wait, action)
        except Exception:
            raise
        finally:
            pass

    def m_cancel(self, name: str) -> bool:
        """Do not call it any more."""
        try:
            return self.m_clock.m_cancel(name)
        except Exception:
            raise
        finally:
            pass

    def m_type_in(self, field: PageEntry | None) -> bool:
        """The keyboard belongs to another field now, or to none."""
        try:
            before, self.m_typing = self.m_typing, field
            if before is None or before is field:
                return False
            if before.m_active:  # Dear PyGui still types in it
                self.m_library.focus_item(self.PARTS[0])
            before.m_leave()
            return self.m_tell(before, "<FocusOut>")
        except Exception:
            raise
        finally:
            pass

    def m_open_menu(self, menu: PageMenu | None) -> bool:
        """Open the list of a menu, or close it."""
        try:
            opened = menu is not None and self.m_menu is not menu
            if self.m_menu is None and not opened:
                return False
            self.m_menu = menu if opened else None
            for field in self.m_fields_shown():  # a press on the list is not meant for them
                self.m_library.configure_item(field.m_item, enabled=not opened and (
                    field.m_options["state"] == "normal"))
            self.m_paint_menu()
            return opened
        except Exception:
            raise
        finally:
            pass

    def m_paint_menu(self) -> bool:
        """Draw the open list above everything."""
        try:
            self.m_library.delete_item(self.PARTS[2], children_only=True)
            if self.m_menu is None:
                return False
            left, top, _, _ = self.m_menu.m_list_box()
            return self.m_menu.m_draw_list(PageBrush(
                self.m_library, self.m_fonts, self.PARTS[2], (left, top)))
        except Exception:
            raise
        finally:
            pass

    def m_fields_shown(self) -> list[PageEntry]:
        """Return the fields that are in the window now."""
        try:
            found, left = [], [self.m_children]
            while left:
                for part in left.pop():
                    if part.m_seen:
                        left.append(part.m_children)
                        if isinstance(part, PageEntry) and part.m_item:
                            found.append(part)
            return found
        except Exception:
            raise
        finally:
            pass

    def m_field_look(self, colour: str, away: int) -> int | str:
        """Return a look for a field: only its text is seen, so far from the left."""
        try:
            ui, name = self.m_library, (colour, away)
            if name not in self.__m_looks:
                with ui.theme() as look:
                    for enabled in (True, False):
                        with ui.theme_component(ui.mvInputText, enabled_state=enabled):
                            for part in ("FrameBg", "FrameBgHovered", "FrameBgActive", "Border"):
                                ui.add_theme_color(getattr(ui, f"mvThemeCol_{part}"), (0, 0, 0, 0))
                            ui.add_theme_color(ui.mvThemeCol_Text, PageColours.s_Colour(colour))
                            ui.add_theme_style(ui.mvStyleVar_FramePadding, away, 0)
                            ui.add_theme_style(ui.mvStyleVar_FrameBorderSize, 0)
                self.__m_looks[name] = look
            return self.__m_looks[name]
        except Exception:
            raise
        finally:
            pass

    def m_surface_new(self) -> PageSurface:
        """Return a new drawing in the window."""
        try:
            return PageSurface(self.m_library, self.PARTS[0])
        except Exception:
            raise
        finally:
            pass

    def m_ask_arrange(self) -> bool:
        """Something may need another place."""
        try:
            self.m_untidy = True
            return True
        except Exception:
            raise
        finally:
            pass

    def m_forget(self, part: PageWidget) -> bool:
        """A part is gone."""
        try:
            self.m_stale.pop(part, None)
            self.__m_notes.pop(part, None)
            if self.m_typing is part:
                self.m_typing = None
            if self.m_mice.m_over is part:
                self.m_mice.m_over = None
            return True
        except Exception:
            raise
        finally:
            pass

    def m_arrange(self) -> bool:
        """Give every part its place, when something changed."""
        try:
            if not self.m_untidy or not self.m_open or self.m_ground_surface is None:
                return False
            self.m_untidy = False
            self.m_round += 1
            self.m_ground_surface.m_fit(self.m_box)
            return self.m_put(self.m_box, self.m_ground_surface)
        except Exception:
            raise
        finally:
            pass

    def m_tell_notes(self) -> bool:
        """Tell the parts that have another size now."""
        try:
            notes, self.__m_notes = self.__m_notes, {}
            for part, (event, what) in notes.items():
                self.m_tell(part, event, what)
            return bool(notes)
        except Exception:
            raise
        finally:
            pass

    def m_settle(self) -> bool:
        """Deal with all that is due, until everything has its place and is drawn."""
        try:
            for _ in range(self.ROUNDS):
                if not any((self.m_clock.m_run(), self.m_arrange(), self.m_tell_notes())):
                    break
            stale, self.m_stale = self.m_stale, {}
            for part in stale:
                if part.m_seen:
                    part.m_paint()
            return bool(stale)
        except Exception:
            raise
        finally:
            pass

    def m_look(self) -> bool:
        """Before every picture; returns whether it looks different."""
        try:
            ui = self.m_library
            if self.m_loop.m_handle and not self.m_pointer.m_shown:
                self.m_begin()
            size = ui.get_viewport_client_width(), ui.get_viewport_client_height()
            if size != self.m_box[2:] and min(size) > 1:
                self.m_box = (0, 0, *size)
                for name in self.PARTS[:2]:
                    ui.configure_item(name, width=size[0], height=size[1])
                self.m_ask_arrange()
            typed = sum(field.m_look() for field in self.m_fields_shown()) > 0
            x, y = self.m_mouse_place()
            moved = self.m_mice.m_move(x, y)
            drawn = self.m_settle()
            if drawn:
                self.m_mice.m_move(x, y)
            self.m_pointer.m_look(0 <= x < size[0] and 0 <= y < size[1])
            return drawn or typed or moved
        except Exception:
            raise
        finally:
            pass

    def m_begin(self) -> bool:
        """The window is there: its contents, not its frame, get the wanted size."""
        try:
            self.m_pointer.m_attach(self.m_loop.m_handle)
            return self.m_loop.m_fit(self.m_sizes[0], self.m_sizes[1])
        except Exception:
            raise
        finally:
            pass
