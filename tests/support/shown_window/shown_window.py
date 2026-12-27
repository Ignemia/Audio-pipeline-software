"""Opens a real window for a test."""

from pathlib import Path
from typing import Any

import pytest

ui: Any = pytest.importorskip("customtkinter")


class ShownWindow:
    """Nothing trains; the window closes by itself."""

    @staticmethod
    def c_Open(
        runs: Path, monkeypatch: pytest.MonkeyPatch, visit: Any, app: Any,
        close_after_ms: int = 2000,
    ) -> bool:
        """Run the window once and call visit inside its event loop."""
        try:
            original = ui.CTk.mainloop

            def Loop(window: Any) -> bool:
                """Run the visit inside the real event loop."""
                window.after(300, Begin, window)
                original(window)
                return True

            def Begin(window: Any) -> bool:
                """Wait for the window: showing it already handles events once."""
                if window._window_exists:
                    return bool(visit())
                window.after(50, Begin, window)
                return False

            with monkeypatch.context() as patch:
                patch.setattr(ui.CTk, "mainloop", Loop)
                return app.m_run(str(runs), str(runs), close_after_ms=close_after_ms) == 0
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Window() -> Any:
        """Open a window outside the screen; opening many in one process can fail once."""
        try:
            for _ in range(4):
                try:
                    window: Any = ui.CTk()
                    window.geometry("1200x800+4000+4000")
                    window.grid_columnconfigure(0, weight=1)
                    window.grid_rowconfigure(0, weight=1)
                    return window
                except Exception:
                    continue
            pytest.skip("no display")
        except Exception:
            raise
        finally:
            pass
