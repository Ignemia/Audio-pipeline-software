"""Decides when the noise remover may rest because the speech gate is closed."""

from src.dsp_nodes.denoise.enums import DenoiseSleepState


class DenoiseSleepController:
    """ACTIVE -> DRAINING when the gate closes -> ASLEEP once the last words are out."""

    def __init__(self) -> None:
        """Start awake."""
        try:
            self.__m_state: DenoiseSleepState = DenoiseSleepState.ACTIVE
            self.__m_silent_samples: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseSleepController") from exc
        finally:
            pass

    def m_update(
        self, is_present: bool, is_silent: bool, n: int, delay_samples: int
    ) -> DenoiseSleepState:
        """Advance by one block; delay_samples is how long speech needs to leave the node.

        The current block is silent itself, so only the silence before it counts as drained.
        """
        try:
            if not is_present or not is_silent:
                self.__m_silent_samples = 0
                self.__m_state = DenoiseSleepState.ACTIVE
            elif self.__m_state != DenoiseSleepState.ASLEEP:
                drained = self.__m_silent_samples >= delay_samples
                self.__m_silent_samples += n
                self.__m_state = DenoiseSleepState.ASLEEP if drained else DenoiseSleepState.DRAINING
            return self.__m_state
        except Exception:
            return DenoiseSleepState.ACTIVE
        finally:
            pass

    def m_get_state(self) -> DenoiseSleepState:
        """Return the state after the last block."""
        try:
            return self.__m_state
        except Exception:
            return DenoiseSleepState.ACTIVE
        finally:
            pass

    def m_reset(self) -> bool:
        """Awake again, with nothing drained."""
        try:
            self.__m_state = DenoiseSleepState.ACTIVE
            self.__m_silent_samples = 0
            return True
        except Exception:
            return False
        finally:
            pass
