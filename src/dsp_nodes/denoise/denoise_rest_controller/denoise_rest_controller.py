"""Lets the model rest while the speech gate earlier in the chain sends only silence."""

from src.dsp_core import DenoiseStatus
from src.dsp_math import DspUnitConverter, SilenceSleepController, SleepState
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_stream_aligner import DenoiseStreamAligner


class DenoiseRestController:
    """Keeps what the gate last said and advances the sleep state block by block."""

    def __init__(self, stream: DenoiseStreamAligner) -> None:
        """stream says how long sound needs to leave the model."""
        try:
            self.__m_stream: DenoiseStreamAligner = stream
            self.__m_sleep: SilenceSleepController = SilenceSleepController()
            self.__m_upstream: tuple[bool, bool, int] = (False, False, 0)
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseRestController") from exc
        finally:
            pass

    def m_set_upstream_gate(self, is_present: bool, is_silent: bool, delay_samples: int) -> bool:
        """Audio thread, before each block: what the speech gate earlier in the chain does."""
        try:
            self.__m_upstream = (is_present, is_silent, delay_samples)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_update(self, sample_count: int, sample_rate: int) -> SleepState:
        """Advance the sleep state by one block and return it."""
        try:
            is_present, is_silent, between = self.__m_upstream
            margin = DspUnitConverter.s_MsToSamples(DenoiseConstants.SLEEP_MARGIN_MS, sample_rate)
            drain = self.__m_stream.m_get_delay_samples() + between + margin
            return self.__m_sleep.m_update(is_present, is_silent, sample_count, drain)
        except Exception:
            return SleepState.ACTIVE
        finally:
            pass

    def m_get_state(self) -> SleepState:
        """Return the state after the last block."""
        try:
            return self.__m_sleep.m_get_state()
        except Exception:
            return SleepState.ACTIVE
        finally:
            pass

    def m_describe(self, status: DenoiseStatus) -> bool:
        """Write into status whether the model rests and whether a speech gate comes before it."""
        try:
            status.m_asleep = self.m_get_state() == SleepState.ASLEEP
            is_present, _, _ = self.__m_upstream
            status.m_speech_gate_first = is_present
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Awake again; what the gate said stays."""
        try:
            return self.__m_sleep.m_reset()
        except Exception:
            return False
        finally:
            pass
