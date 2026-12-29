"""A sounddevice stream without a device: it remembers its settings and calls back on demand."""

from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

import numpy as np

STEPS = ("start", "stop", "close")
STREAM_IS_STOPPED = -9983  # paStreamIsStopped


class FakePortAudioStream:
    """Input or output stream; m_handle has the names and exceptions of the sounddevice package."""

    def __init__(self, samplerate: float | None = None, **settings: Any) -> None:
        """Take what the caller asked for; m_failing_steps names the calls that raise."""
        try:
            self.m_settings: dict[str, Any] = settings
            self.m_closed: bool = False
            self.m_failing_steps: set[str] = set()
            self.m_handle: SimpleNamespace = SimpleNamespace(
                samplerate=samplerate,
                latency=0.0,
                active=False,
                **{step: self.__m_build_step(step) for step in STEPS},
            )
        except Exception:
            raise
        finally:
            pass

    def __m_build_step(self, step: str) -> Callable[[], bool]:
        """Return the start, stop or close of the real package."""
        try:

            def run_step(ignore_errors: bool = step != "start") -> bool:
                """Change the state, or raise as the package does: a stop or close only if asked."""
                if step in self.m_failing_steps or self.m_closed:
                    if ignore_errors:
                        return False
                    raise RuntimeError(f"PortAudio: {step} failed")
                if step == "stop" and not self.m_is_active() and not ignore_errors:
                    raise RuntimeError("PortAudio: stream is stopped", STREAM_IS_STOPPED)
                self.m_handle.active = step == "start"
                self.m_closed = step == "close"
                return True

            return run_step
        except Exception:
            raise
        finally:
            pass

    def m_is_active(self) -> bool:
        """Return True between the start and the stop."""
        try:
            return self.m_handle.active
        except Exception:
            raise
        finally:
            pass

    def m_call_back(self, samples: np.ndarray) -> bool:
        """Play the driver: hand over (or ask for) one buffer; False while not running."""
        try:
            if not self.m_is_active():
                return False
            self.m_settings["callback"](samples, samples.shape[0], None, None)
            return True
        except Exception:
            raise
        finally:
            pass
