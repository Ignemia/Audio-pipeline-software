"""Decides when a heavy filter may rest because nothing but silence reaches it."""

from src.dsp_math.silence_sleep_controller.enums import SleepState


class SilenceSleepController:
    """ACTIVE -> DRAINING when the silence begins -> ASLEEP once the last sound is out."""

    def __init__(self) -> None:
        """Start awake."""
        try:
            self.__m_state: SleepState = SleepState.ACTIVE
            self.__m_silent_samples: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize SilenceSleepController") from exc
        finally:
            pass

    def m_update(
        self, is_present: bool, is_silent: bool, sample_count: int, delay_samples: int
    ) -> SleepState:
        """Advance by one block; delay_samples is how long sound needs to leave the filter.

        The current block is silent itself, so only the silence before it counts as drained.
        """
        try:
            if not is_present or not is_silent:
                self.__m_silent_samples = 0
                self.__m_state = SleepState.ACTIVE
            elif self.__m_state != SleepState.ASLEEP:
                drained = self.__m_silent_samples >= delay_samples
                self.__m_silent_samples += sample_count
                self.__m_state = SleepState.ASLEEP if drained else SleepState.DRAINING
            return self.__m_state
        except Exception:
            return SleepState.ACTIVE
        finally:
            pass

    def m_get_state(self) -> SleepState:
        """Return the state after the last block."""
        try:
            return self.__m_state
        except Exception:
            return SleepState.ACTIVE
        finally:
            pass

    def m_reset(self) -> bool:
        """Awake again, with nothing drained."""
        try:
            self.__m_state = SleepState.ACTIVE
            self.__m_silent_samples = 0
            return True
        except Exception:
            return False
        finally:
            pass
