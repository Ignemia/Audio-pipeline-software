"""Stand-in for the downloaded MLX program: gives the input back, 63 ms later."""

import threading
from pathlib import Path
from types import SimpleNamespace

import numpy as np


class FakeMlxModel:
    """Plays the module, the model and the stream; remembers which threads used it."""

    DELAY: int = 3008

    def __init__(self) -> None:
        """Nothing was pushed yet."""
        try:
            self.m_threads: set[int] = set()
            self.m_gate: threading.Event = threading.Event()
            self.m_gate.set()
            self.m_history: np.ndarray = np.zeros(0, np.float32)
        except Exception:
            raise
        finally:
            pass

    def m_as_module(self) -> SimpleNamespace:
        """Return an object with the names of the real program."""
        try:
            return SimpleNamespace(VoiceIsolator=self.m_open)
        except Exception:
            raise
        finally:
            pass

    def m_open(self, folder: Path, lookahead_frames: int) -> SimpleNamespace:
        """Load the model."""
        try:
            assert folder and lookahead_frames == 2
            return SimpleNamespace(stream=self.m_stream)
        except Exception:
            raise
        finally:
            pass

    def m_stream(self, block_frames: int) -> SimpleNamespace:
        """Open a fresh stream."""
        try:
            assert block_frames == 2
            self.m_history = np.zeros(0, np.float32)
            return SimpleNamespace(push=self.m_push)
        except Exception:
            raise
        finally:
            pass

    def m_push(self, samples: np.ndarray) -> np.ndarray:
        """Return only samples older than the delay, none at the start."""
        try:
            self.m_threads.add(threading.get_ident())
            self.m_gate.wait(timeout=30.0)
            self.m_history = np.concatenate((self.m_history, samples))
            count = max(self.m_history.size - self.DELAY, 0)
            ready, self.m_history = self.m_history[:count], self.m_history[count:]
            return ready
        except Exception:
            raise
        finally:
            pass
