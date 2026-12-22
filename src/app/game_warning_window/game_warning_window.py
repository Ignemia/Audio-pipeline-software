"""Small always-on-top window next to the game; it never draws inside the game."""

import gc
import threading
import tkinter
from collections.abc import Callable

from src.app.enums import GameWarningAction
from src.app.game_warning_constants import GameWarningConstants as C
from src.app.global_hotkey_listener import GlobalHotkeyListener
from src.dsp_core import ServiceResult, StatusCode


class GameWarningWindow:
    """One window at a time, on its own thread, with three buttons and three hotkeys."""

    THREAD_NAME: str = "game-warning-window"
    CLOSE_CHECK_MS: int = 100
    MARGIN_PX: int = 24
    WRAP_PX: int = 380
    BACKGROUND: str = "#1b1f2a"
    BUTTON: str = "#2b3245"
    TEXT: str = "#f2f4f8"

    def __init__(self) -> None:
        """Start closed."""
        try:
            self.__m_close: threading.Event | None = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize GameWarningWindow") from exc
        finally:
            pass

    def m_show(
        self, message: str, on_action: Callable[[GameWarningAction], bool]
    ) -> ServiceResult[bool]:
        """Open the window; on_action runs once a button or hotkey is pressed."""
        try:
            self.m_close()
            close = threading.Event()
            self.__m_close = close
            threading.Thread(
                target=self.__m_run,
                args=(message, on_action, close),
                name=self.THREAD_NAME,
                daemon=True,
            ).start()
            return ServiceResult.s_Ok(True, "Warning shown")
        except Exception as exc:
            return ServiceResult.s_Err(f"Warning window failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_close(self) -> bool:
        """Ask the window to close; its own thread does it."""
        try:
            if self.__m_close is None:
                return False
            self.__m_close.set()
            self.__m_close = None
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_run(
        self,
        message: str,
        on_action: Callable[[GameWarningAction], bool],
        close: threading.Event,
    ) -> bool:
        """Thread body: build the window, serve it until it closes, free the hotkeys."""
        hotkeys = GlobalHotkeyListener(
            C.HOTKEY_MODIFIERS,
            {key: (lambda a=action: on_action(a)) for action, _, _, key in C.BUTTONS},
        )
        try:
            root = self.__m_build(message, on_action)
            hotkeys.m_start()

            def Check_Close() -> bool:
                """Leave the loop when asked; Tk may only be touched by this thread."""
                try:
                    if close.is_set():
                        root.destroy()
                        return True
                    root.after(self.CLOSE_CHECK_MS, Check_Close)
                    return False
                except tkinter.TclError:
                    return True
                finally:
                    pass

            Check_Close()
            root.mainloop()
            return True
        except Exception:
            return False
        finally:
            hotkeys.m_stop()
            gc.collect()  # Tk objects must be freed by the thread that made them

    def __m_build(self, message: str, on_action: Callable[[GameWarningAction], bool]) -> tkinter.Tk:
        """Create the window in the top right corner without taking the keyboard."""
        try:
            root = tkinter.Tk()
            root.withdraw()
            root.title(C.TITLE)
            root.overrideredirect(True)
            root.attributes("-topmost", True)
            root.configure(background=self.BACKGROUND, padx=16, pady=12)
            tkinter.Label(
                root,
                text=message,
                wraplength=self.WRAP_PX,
                justify="left",
                background=self.BACKGROUND,
                foreground=self.TEXT,
                font=("Segoe UI", 11),
            ).pack(anchor="w", pady=(0, 8))
            for action, label, hotkey, _ in C.BUTTONS:
                tkinter.Button(
                    root,
                    text=f"{label}   [{hotkey}]",
                    command=lambda a=action: on_action(a),
                    anchor="w",
                    relief="flat",
                    takefocus=False,
                    background=self.BUTTON,
                    foreground=self.TEXT,
                    activebackground=self.BUTTON,
                    activeforeground=self.TEXT,
                    font=("Segoe UI", 10),
                ).pack(fill="x", pady=2)
            root.update_idletasks()
            left = root.winfo_screenwidth() - root.winfo_reqwidth() - self.MARGIN_PX
            root.geometry(f"+{max(0, left)}+{self.MARGIN_PX}")
            root.deiconify()
            return root
        except Exception as exc:
            raise RuntimeError(f"Warning window failed: {exc}") from exc
        finally:
            pass
