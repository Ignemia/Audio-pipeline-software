"""Owns a Dear PyGui window and the only thread that touches it."""

import ctypes
import inspect
import threading
import time
from collections.abc import Callable
from typing import Any

from tools.desktop_ui.desktop_theme import DesktopTheme
from tools.desktop_ui.graphics_card import GraphicsCard
from tools.desktop_ui.quiet_start import QuietStart
from tools.vad_training.torch_module_host import TorchModuleHost


class DesktopLoop:
    """Draws up to MOST_PICTURES a second while somebody uses the window, a few pictures when
    there is news, and CALM_PICTURES otherwise: the card belongs to trainings and games.

    look is asked before every picture and says whether it changed something. drawn gets the
    milliseconds of every picture. Everything runs in the thread that called m_run, callbacks of
    the controls included; only m_wake and m_stop may be called from others.
    """

    MOST_PICTURES: int = 60
    CALM_PICTURES: int = 5
    CALM_AFTER_SECONDS: float = 2.0
    AFTER_NEWS: int = 3  # pictures; Dear ImGui needs more than one until all has its place
    INPUT: int = 0x0407  # mouse, keys, touch
    ANY: int = 0x04FF
    AVAILABLE: int = 0x0004  # also what came in before the waiting began
    PLACE: tuple[int, int] = (80, 60)

    def __init__(
        self, look: Callable[[], bool] = bool, drawn: Callable[[float], Any] = bool,
        problem: Callable[[str], Any] = str,
    ) -> None:
        """problem gets the text of an error in a callback; the window goes on."""
        try:
            self.m_look: Callable[[], bool] = look
            self.__m_drawn: Callable[[float], Any] = drawn
            self.__m_problem: Callable[[str], Any] = problem
            self.__m_ui: Any = TorchModuleHost().m_require(DesktopTheme.LIBRARY)
            self.__m_news: threading.Event = threading.Event()
            self.__m_end: threading.Event = threading.Event()
            self.__m_left: int = 0  # pictures to draw at once
            self.__m_calm_from: float = 0.0
            self.__m_due: float = 0.0  # when the next picture may begin
            self.m_theme: DesktopTheme = DesktopTheme()
            self.m_handle: int = 0
            self.m_card: str = ""
            self.m_refused: int = 0  # activations at the start
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DesktopLoop: {exc}") from exc
        finally:
            pass

    def m_run(
        self, title: str, size: tuple[int, int], build: Callable[[], Any], card: str = "",
        icon: str = "", least: tuple[int, int] | None = None,
    ) -> int:
        """Open the window quietly and draw until it is closed; returns the exit code.

        build makes the contents for the scale of m_theme, and is called again for another one.
        Without a least size the window cannot get smaller than it is at first.
        """
        ui = self.__m_ui
        try:
            scale, chosen = QuietStart.s_SetAware(), GraphicsCard.s_Choose(card)
            self.m_card = chosen.m_name
            ui.create_context()
            ui.configure_app(device=chosen.m_index, manual_callback_management=True)
            self.m_theme.m_bind(scale)
            build()
            wide, high = (round(side * scale) for side in size)
            low = [round(side * scale) for side in least or size]
            ui.create_viewport(
                title=title, width=wide, height=high, min_width=low[0], min_height=low[1],
                x_pos=QuietStart.OUTSIDE, y_pos=QuietStart.OUTSIDE, vsync=False,
                clear_color=DesktopTheme.s_Colour("APP"), small_icon=icon, large_icon=icon,
            )
            ui.setup_dearpygui()
            self.m_refused = QuietStart.s_Show(lambda: self.__m_open(title), self.PLACE)
            while ui.is_dearpygui_running() and not self.__m_end.is_set():
                self.__m_rescale(least or size, build)
                self.__m_picture()
                self.__m_rest()
            return 0
        except Exception as exc:
            raise RuntimeError(f"the window cannot be shown: {exc}") from exc
        finally:
            handle, self.m_handle = self.m_handle, 0
            ui.destroy_context()
            QuietStart.s_Close(handle)

    def __m_open(self, title: str) -> int:
        """Let Dear PyGui show the window and draw once: it moves it with the first picture."""
        try:
            self.__m_ui.show_viewport()
            self.__m_ui.render_dearpygui_frame()
            self.m_handle = QuietStart.s_Find(title)
            QuietStart.s_Dark(self.m_handle)
            return self.m_handle
        except Exception:
            raise
        finally:
            pass

    def __m_rescale(self, least: tuple[int, int], build: Callable[[], Any]) -> bool:
        """The window came to a screen with another scale: make everything in that size."""
        try:
            ui, scale, before = (
                self.__m_ui, QuietStart.s_Scale(self.m_handle), self.m_theme.m_scale)
            if scale == before:
                return False
            wide, high = (side / before for side in (
                ui.get_viewport_client_width(), ui.get_viewport_client_height()))
            self.m_theme.m_bind(scale)
            self.m_fit((wide, high), least)
            build()
            self.__m_left = self.AFTER_NEWS
            return True
        except Exception:
            raise
        finally:
            pass

    def m_fit(self, size: tuple[float, float], least: tuple[int, int]) -> bool:
        """Give the contents of the open window a size, at 100 %; the frame comes on top."""
        try:
            ui, scale = self.__m_ui, self.m_theme.m_scale
            edges = (ui.get_viewport_width() - ui.get_viewport_client_width(),
                     ui.get_viewport_height() - ui.get_viewport_client_height())
            whole, low = ([round(side * scale) + edge for side, edge in zip(
                sides, edges, strict=True)] for sides in (size, least))
            ui.set_viewport_min_width(low[0])
            ui.set_viewport_min_height(low[1])
            return QuietStart.s_Resize(self.m_handle, (whole[0], whole[1]))
        except Exception:
            raise
        finally:
            pass

    def __m_picture(self) -> bool:
        """Take news, draw, and do what the controls asked for."""
        try:
            begin = time.perf_counter()
            if self.__m_news.is_set():
                self.__m_news.clear()
                self.__m_left = self.AFTER_NEWS
            if self.m_look():
                self.__m_left = self.AFTER_NEWS
            self.__m_ui.render_dearpygui_frame()
            for job in self.__m_ui.get_callback_queue() or []:
                self.__m_left = self.AFTER_NEWS
                self.__m_call(job)
            self.__m_left = max(0, self.__m_left - 1)
            self.__m_drawn(1000.0 * (time.perf_counter() - begin))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_call(self, job: Any) -> bool:
        """Call what a control asked for, with as many of its arguments as it takes."""
        try:
            wanted, *given = job
            if wanted is None:
                return False
            wanted(*given[: len(inspect.signature(wanted).parameters)])
            return True
        except Exception as exc:
            self.__m_problem(f"{type(exc).__name__}: {exc}")
            return False
        finally:
            pass

    def __m_rest(self) -> bool:
        """Wait until the next picture is due; input and news end a long wait at once."""
        try:
            now = time.perf_counter()
            busy = self.__m_left > 0 or now < self.__m_calm_from
            self.__m_due = max(now, self.__m_due + 1.0 / self.MOST_PICTURES)
            time.sleep(self.__m_due - now if busy else 0.0)
            user = ctypes.WinDLL("user32")
            if not busy and not self.__m_news.is_set():
                came = user.MsgWaitForMultipleObjectsEx(
                    0, None, 1000 // self.CALM_PICTURES, self.ANY, self.AVAILABLE)
                self.__m_left = self.AFTER_NEWS if came == 0 else 0
            if user.GetQueueStatus(self.INPUT) & self.INPUT:
                self.__m_calm_from = time.perf_counter() + self.CALM_AFTER_SECONDS
            return busy
        except (AttributeError, OSError) as exc:
            raise RuntimeError(f"the window cannot wait: {exc}") from exc
        finally:
            pass

    def m_wake(self) -> bool:
        """Ask for a new picture, from any thread."""
        try:
            self.__m_news.set()
            handle = self.m_handle
            return bool(handle and ctypes.WinDLL("user32").PostMessageW(
                ctypes.c_void_p(handle), 0, None, None))
        except (AttributeError, OSError):
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Close the window, from any thread."""
        try:
            self.__m_end.set()
            return self.m_wake()
        except Exception:
            return False
        finally:
            pass
