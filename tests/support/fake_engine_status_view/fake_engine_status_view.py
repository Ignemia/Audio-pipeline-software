"""Controllable engine status source for the diagnostics probe tests."""

from src.audio import AudioEngineConfig, AudioEngineStatus
from src.dsp_math import RingBufferMetrics


class FakeEngineStatusView:
    """Duck-types IEngineStatusView; tests mutate the public fields between polls."""

    def __init__(self) -> None:
        """Start RUNNING with no errors and clean rings."""
        try:
            self.m_status: AudioEngineStatus = AudioEngineStatus.RUNNING
            self.m_config: AudioEngineConfig = AudioEngineConfig()
            self.m_errors: int = 0
            self.m_last_error: str = ""
            self.m_overruns: int = 0
            self.m_underruns: int = 0
            self.m_loopback: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_get_status(self) -> AudioEngineStatus:
        """Return the scripted status."""
        try:
            return self.m_status
        except Exception:
            return AudioEngineStatus.ERROR
        finally:
            pass

    def m_get_config(self) -> AudioEngineConfig:
        """Return the scripted configuration."""
        try:
            return self.m_config
        except Exception:
            return AudioEngineConfig()
        finally:
            pass

    def m_get_dsp_error_count(self) -> int:
        """Return the scripted DSP error count."""
        try:
            return self.m_errors
        except Exception:
            return 0
        finally:
            pass

    def m_get_last_dsp_error(self) -> str:
        """Return the scripted last error text."""
        try:
            return self.m_last_error
        except Exception:
            return ""
        finally:
            pass

    def m_get_ring_metrics(self) -> dict[str, RingBufferMetrics]:
        """Return one input ring with the scripted overrun/underrun counters."""
        try:
            return {"input_ring": RingBufferMetrics(1024, 0, self.m_overruns, self.m_underruns)}
        except Exception:
            return {}
        finally:
            pass

    def m_is_loopback_wanted(self) -> bool:
        """Return the scripted loopback state."""
        try:
            return self.m_loopback
        except Exception:
            return False
        finally:
            pass
