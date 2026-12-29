"""Channel and frame helpers shared by the VAD hook broadcaster tests."""

import json

from src.api import SseClientChannel, SsePopOutcome, VadHookBroadcasterService


class VadHookTestHelpers:
    """Open clients, drain queued frames without blocking and decode their JSON payloads."""

    @staticmethod
    def s_Open(svc: VadHookBroadcasterService) -> SseClientChannel:
        """Open a client and return its (non-None) channel."""
        try:
            channel = svc.m_open_client().m_get_data()
            assert channel is not None
            return channel
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Drain(channel: SseClientChannel) -> list[bytes]:
        """Pop every queued frame without blocking."""
        try:
            frames: list[bytes] = []
            while channel.m_get_pending_count() > 0:
                outcome, frame = channel.m_pop(0.01)
                assert outcome == SsePopOutcome.FRAME
                frames.append(frame)
            return frames
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Payloads(frames: list[bytes]) -> list[dict]:
        """Decode the JSON data line of each SSE frame."""
        try:
            out: list[dict] = []
            for frame in frames:
                for line in frame.decode().splitlines():
                    if line.startswith("data: "):
                        out.append(json.loads(line[6:]))
            return out
        except Exception:
            raise
        finally:
            pass
