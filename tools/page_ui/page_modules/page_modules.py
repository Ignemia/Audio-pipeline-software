"""Lets the pages run on Dear PyGui without knowing it."""

import importlib
import importlib.machinery
import sys
from types import ModuleType, SimpleNamespace
from typing import Any

from tools.page_ui.drawn_brush import DrawnBrush
from tools.page_ui.drawn_font import DrawnFont
from tools.page_ui.drawn_picture import DrawnPicture
from tools.page_ui.page_bar import PageBar
from tools.page_ui.page_button import PageButton
from tools.page_ui.page_canvas import PageCanvas
from tools.page_ui.page_entry import PageEntry
from tools.page_ui.page_frame import PageFrame
from tools.page_ui.page_label import PageLabel
from tools.page_ui.page_list import PageList
from tools.page_ui.page_menu import PageMenu
from tools.page_ui.page_scroll_bar import PageScrollBar
from tools.page_ui.page_scroll_frame import PageScrollFrame
from tools.page_ui.page_segments import PageSegments
from tools.page_ui.page_slider import PageSlider
from tools.page_ui.page_style import PageStyle
from tools.page_ui.page_switch import PageSwitch
from tools.page_ui.page_window import PageWindow


class PageModules:
    """Stands in for customtkinter, tkinter and the drawing of PIL in this process.

    It has to be done before a page is imported, and only in a process that shows nothing else.
    Trainings are processes of their own: they never see it.
    """

    PARTS: dict[str, Any] = {
        "CTk": PageWindow, "CTkFrame": PageFrame, "CTkLabel": PageLabel, "CTkButton": PageButton,
        "CTkEntry": PageEntry, "CTkOptionMenu": PageMenu, "CTkSegmentedButton": PageSegments,
        "CTkSwitch": PageSwitch, "CTkSlider": PageSlider, "CTkProgressBar": PageBar,
        "CTkScrollbar": PageScrollBar, "CTkScrollableFrame": PageScrollFrame,
    }
    PICTURES: tuple[str, ...] = ("PIL.Image", "PIL.ImageDraw", "PIL.ImageFont", "PIL.ImageTk")

    @staticmethod
    def s_Module(
        name: str, contents: dict[str, Any], real: ModuleType | None = None
    ) -> ModuleType:
        """Put a module under a name; what it does not have comes from the real one."""
        try:
            module = ModuleType(name)
            if real is not None:
                module.__dict__.update(real.__dict__)
            module.__dict__.update(contents)
            module.__spec__ = importlib.machinery.ModuleSpec(name, None)
            before, sys.modules[name] = sys.modules.get(name), module
            if before is not None:  # some of the shared modules were imported for this package
                for user in [one for key, one in sys.modules.items() if key.startswith("tools.")]:
                    for word, value in list(vars(user).items()):
                        if value is before:
                            setattr(user, word, module)
            return module
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Install() -> bool:
        """Do it once; returns whether it was done now."""
        try:
            if DrawnPicture.LIBRARY is not None:
                return False
            image, draw, font = (
                importlib.import_module(name) for name in PageModules.PICTURES[:3])
            DrawnPicture.LIBRARY, DrawnPicture.PAINTER = image, draw
            DrawnFont.LIBRARY = PageWindow.FILES = font
            put = PageModules.s_Module
            put("PIL.Image", {"new": DrawnPicture.s_New, "fromarray": DrawnPicture.s_From}, image)
            put("PIL.ImageDraw", {"Draw": DrawnBrush}, draw)
            put("PIL.ImageFont", {"truetype": DrawnFont, "load_default": DrawnFont.s_Load}, font)
            put("PIL.ImageTk", {"PhotoImage": DrawnPicture.s_Same})
            lists = put("tkinter.ttk", {"Treeview": PageList, "Style": PageStyle})
            put("tkinter", {"Canvas": PageCanvas, "TclError": RuntimeError, "ttk": lists})
            scales = SimpleNamespace(get_window_scaling=lambda window: window.m_scale)
            put("customtkinter", {
                **PageModules.PARTS, "set_appearance_mode": str, "ScalingTracker": scales})
            return True
        except Exception:
            raise
        finally:
            pass
