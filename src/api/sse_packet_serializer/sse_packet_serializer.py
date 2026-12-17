"""Pure functions rendering Server-Sent-Events frames (bytes) for the telemetry stream."""

import json
import math
from typing import Any

from src.api.telemetry_stream_constants import TelemetryStreamConstants
from src.api.telemetry_stream_packet_keys import TelemetryStreamPacketKeys
from src.api.vad_hook_constants import VadHookConstants
from src.dsp_core import VoiceActivityEvent


class SsePacketSerializer:
    """Renders WHATWG-valid SSE frames, comments, the retry preamble and v1 telemetry packets."""

    @staticmethod
    def c_StripLineBreaks(text: str) -> str:
        """Remove CR and LF so a single-line SSE field can never be split or injected."""
        try:
            return text.replace("\r", "").replace("\n", "")
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def c_Sanitize(value: Any) -> Any:
        """Replace NaN and infinity by None (recursively) so the frame stays valid JSON."""
        try:
            if isinstance(value, float):
                return value if math.isfinite(value) else None
            if isinstance(value, dict):
                return {k: SsePacketSerializer.c_Sanitize(v) for k, v in value.items()}
            if isinstance(value, (list, tuple)):
                return [SsePacketSerializer.c_Sanitize(v) for v in value]
            return value
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_Frame(event: str, data_json: str, event_id: int | None) -> bytes:
        """Build one SSE frame: optional id, event, one data line per input line, blank line."""
        try:
            lines: list[str] = []
            if event_id is not None:
                lines.append(f"id: {event_id}")
            lines.append(f"event: {SsePacketSerializer.c_StripLineBreaks(event)}")
            for data_line in data_json.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
                lines.append(f"data: {data_line}")
            return ("\n".join(lines) + "\n\n").encode("utf-8")
        except Exception:
            return b""
        finally:
            pass

    @staticmethod
    def s_Comment(text: str) -> bytes:
        """Build a keep-alive comment frame ': text\\n\\n'."""
        try:
            return f": {SsePacketSerializer.c_StripLineBreaks(text)}\n\n".encode()
        except Exception:
            return b""
        finally:
            pass

    @staticmethod
    def s_RetryPreamble(retry_ms: int) -> bytes:
        """Build the 'retry: N' reconnection hint sent once per connection."""
        try:
            return f"retry: {retry_ms}\n\n".encode("ascii")
        except Exception:
            return b""
        finally:
            pass

    @staticmethod
    def s_TelemetryFrame(packet_dict: dict[str, object], timestamp_ns: int, seq: int) -> bytes:
        """Wrap the unchanged snapshot dict in the v1 envelope and render it as one frame."""
        try:
            envelope: dict[str, object] = {
                TelemetryStreamPacketKeys.V: TelemetryStreamConstants.PACKET_VERSION,
                TelemetryStreamPacketKeys.SEQ: seq,
                TelemetryStreamPacketKeys.T_NS: timestamp_ns,
                TelemetryStreamPacketKeys.DATA: SsePacketSerializer.c_Sanitize(packet_dict),
                TelemetryStreamPacketKeys.RTA: None,
            }
            data_json = json.dumps(envelope, separators=(",", ":"), allow_nan=False)
            return SsePacketSerializer.s_Frame(TelemetryStreamConstants.EVENT_NAME, data_json, seq)
        except Exception:
            return b""
        finally:
            pass

    @staticmethod
    def s_VadFrame(event: VoiceActivityEvent) -> bytes:
        """Render one speech edge as an 'event: vad' frame whose id is the node edge sequence."""
        try:
            data_json = json.dumps(
                SsePacketSerializer.c_Sanitize(event.m_to_dict()),
                separators=(",", ":"),
                allow_nan=False,
            )
            return SsePacketSerializer.s_Frame(VadHookConstants.EVENT_NAME, data_json, event.m_seq)
        except Exception:
            return b""
        finally:
            pass

    @staticmethod
    def s_VadSnapshotFrame(events: list[VoiceActivityEvent]) -> bytes:
        """Render the connect-time state of every source as one 'event: snapshot' frame."""
        try:
            body = {"nodes": [SsePacketSerializer.c_Sanitize(e.m_to_dict()) for e in events]}
            data_json = json.dumps(body, separators=(",", ":"), allow_nan=False)
            return SsePacketSerializer.s_Frame(
                VadHookConstants.SNAPSHOT_EVENT_NAME, data_json, None
            )
        except Exception:
            return b""
        finally:
            pass
