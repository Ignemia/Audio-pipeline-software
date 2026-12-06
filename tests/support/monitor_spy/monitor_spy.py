"""Spy counter tracking monitor blocks pushed by AudioEngineService."""

import numpy as np

from tests.support.engine_stack import EngineStack


class MonitorSpy:
    """Counts blocks pushed to the browser monitor."""

    def __init__(self, stack: EngineStack) -> None:
        """Bind spy to original m_push_monitor_block callback."""
        try:
            self.m_count: int = 0
            self.__m_orig = stack.m_engine.m_browser_stream.m_push_monitor_block
        except Exception:
            raise
        finally:
            pass

    def m_push(self, block: np.ndarray) -> int:
        """Increment call count and delegate to original browser stream pusher."""
        try:
            self.m_count += 1
            return self.__m_orig(block)
        except Exception:
            raise
        finally:
            pass
