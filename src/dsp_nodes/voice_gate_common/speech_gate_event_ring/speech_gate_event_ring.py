"""Pre-allocated SPSC ring of gate edge events: DSP thread -> hook broadcaster (plan G7)."""

from src.dsp_core import VoiceActivityEvent
from src.dsp_nodes.voice_gate_common.voice_gate_constants import VoiceGateConstants


class SpeechGateEventRing:
    """Fixed-capacity FIFO; when full the newest event is dropped and counted."""

    def __init__(self, capacity: int = VoiceGateConstants.EVENT_RING_CAPACITY) -> None:
        """Pre-allocate capacity slots."""
        try:
            self.__m_capacity: int = max(1, capacity)
            self.__m_slots: list[VoiceActivityEvent | None] = [None] * self.__m_capacity
            self.__m_write: int = 0
            self.__m_read: int = 0
            self.__m_dropped: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpeechGateEventRing") from exc
        finally:
            pass

    def m_get_capacity(self) -> int:
        """Return the slot count."""
        try:
            return self.__m_capacity
        except Exception:
            return 0
        finally:
            pass

    def m_push(self, event: VoiceActivityEvent) -> bool:
        """Producer: enqueue event; False (and counted) when the ring is full."""
        try:
            if self.__m_write - self.__m_read >= self.__m_capacity:
                self.__m_dropped += 1
                return False
            self.__m_slots[self.__m_write % self.__m_capacity] = event
            self.__m_write += 1
            return True
        except Exception:
            return False
        finally:
            pass

    def m_pop_into(self, out: list[VoiceActivityEvent], max_n: int) -> int:
        """Consumer: append up to max_n events to out in FIFO order; returns the count."""
        try:
            count = 0
            while count < max_n and self.__m_read < self.__m_write:
                idx = self.__m_read % self.__m_capacity
                event = self.__m_slots[idx]
                self.__m_slots[idx] = None
                self.__m_read += 1
                if event is not None:
                    out.append(event)
                    count += 1
            return count
        except Exception:
            return 0
        finally:
            pass

    def m_get_pending(self) -> int:
        """Return queued events."""
        try:
            return self.__m_write - self.__m_read
        except Exception:
            return 0
        finally:
            pass

    def m_get_dropped(self) -> int:
        """Return events dropped because the consumer lagged."""
        try:
            return self.__m_dropped
        except Exception:
            return 0
        finally:
            pass

    def m_clear(self) -> bool:
        """Drop queued events (counter kept)."""
        try:
            for i in range(self.__m_capacity):
                self.__m_slots[i] = None
            self.__m_read = self.__m_write
            return True
        except Exception:
            return False
        finally:
            pass
