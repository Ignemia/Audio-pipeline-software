"""Started and closed state of a speaker stream stand-in, kept as the WASAPI stream keeps it."""

from abc import abstractmethod

from src.audio import ILoopbackStream, LoopbackPacket


class BaseLoopbackStream(ILoopbackStream):
    """Gives packets only while it runs; a stopped or closed stream answers with an error."""

    def __init__(self, can_start: bool = True) -> None:
        """Start as an opened stream that does not capture yet."""
        try:
            self.m_can_start: bool = can_start
            self.m_is_started: bool = False
            self.m_is_closed: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Start, unless refused, closed or already running."""
        try:
            if not self.m_can_start or self.m_is_closed or self.m_is_started:
                return False
            self.m_is_started = True
            return True
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop; False when it does not run."""
        try:
            was_started, self.m_is_started = self.m_is_started, False
            return was_started
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Release the stream; a closed one cannot be started again."""
        try:
            self.m_is_started = False
            self.m_is_closed = True
            return True
        except Exception:
            raise
        finally:
            pass

    def m_read_packet(self, max_frames: int) -> LoopbackPacket:
        """Return the next packet, or an error while the stream does not run."""
        try:
            if not self.m_is_started:
                return LoopbackPacket.s_Empty(is_error=True)
            return self.m_take_packet(max_frames)
        except Exception:
            raise
        finally:
            pass

    @abstractmethod
    def m_take_packet(self, max_frames: int) -> LoopbackPacket:
        """Return the next packet of a running stream."""
        try:
            _ = max_frames
            return LoopbackPacket.s_Empty()
        except Exception:
            raise
        finally:
            pass
