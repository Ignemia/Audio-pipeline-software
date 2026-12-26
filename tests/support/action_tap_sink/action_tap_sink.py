"""Tap listener that runs an action in the middle of a block."""

from collections.abc import Callable

import numpy as np

from src.dsp_core import IAudioTapSink


class ActionTapSink(IAudioTapSink):
    """Always armed; runs the action once, when the first block is offered to it."""

    def __init__(self, run_action: Callable[[], bool]) -> None:
        """Remember what to do on the first offer."""
        try:
            self.__m_run_action: Callable[[], bool] = run_action
            self.m_action_results: list[bool] = []
        except Exception:
            raise
        finally:
            pass

    def m_is_armed(self) -> bool:
        """This listener is always waiting for audio."""
        try:
            return True
        except Exception:
            return False
        finally:
            pass

    def m_offer(self, tap_id: str, block: np.ndarray) -> bool:
        """Run the action on the first offer only."""
        try:
            _ = (tap_id, block)
            if not self.m_action_results:
                self.m_action_results.append(self.__m_run_action())
            return True
        except Exception:
            return False
        finally:
            pass
