"""Pure functions rendering Server-Sent-Events frames (bytes) for the SSE streams."""

import json
import math
from typing import Any

import numpy as np

from src.api.spectrum_stream_constants import SpectrumStreamConstants
from src.api.telemetry_stream_constants import TelemetryStreamConstants
from src.api.telemetry_stream_packet_keys import TelemetryStreamPacketKeys
from src.api.vad_hook_constants import VadHookConstants
from src.dsp_core import VoiceActivityEvent
from src.dsp_math import BlendedBandAnalyzer
from src.visualizer import SpectrumFrame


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
                return {
                    key: SsePacketSerializer.c_Sanitize(item) for key, item in value.items()
                }
            if isinstance(value, (list, tuple)):
                return [SsePacketSerializer.c_Sanitize(item) for item in value]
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
    def c_FiniteList(values: np.ndarray, fallback: float) -> list[float]:
        """Turn an array into floats, with fallback in place of NaN and infinity."""
        try:
            return np.where(np.isfinite(values), values, fallback).astype(float).tolist()
        except Exception as exc:
            raise RuntimeError("Spectrum values cannot be listed") from exc
        finally:
            pass

    @staticmethod
    def s_SpectrumFrame(spectrum: SpectrumFrame, seq: int) -> bytes:
        """Render one spectrum picture as an 'event: spectrum' frame (levels to 0.1 dB)."""
        try:
            floor_db = BlendedBandAnalyzer.FLOOR_DB
            decimals = SpectrumStreamConstants.LEVEL_DECIMALS
            before_db, after_db = (
                [
                    round(level, decimals)
                    for level in SsePacketSerializer.c_FiniteList(levels, floor_db)
                ]
                for levels in (spectrum.m_before_db, spectrum.m_after_db)
            )
            message: dict[str, object] = {
                SpectrumStreamConstants.KEY_V: SpectrumStreamConstants.PACKET_VERSION,
                SpectrumStreamConstants.KEY_SEQ: seq,
                SpectrumStreamConstants.KEY_ACTIVE: spectrum.m_active,
                SpectrumStreamConstants.KEY_FREQS_HZ: SsePacketSerializer.c_FiniteList(
                    spectrum.m_freqs_hz, 0.0
                ),
                SpectrumStreamConstants.KEY_BEFORE_DB: before_db,
                SpectrumStreamConstants.KEY_AFTER_DB: after_db,
            }
            data_json = json.dumps(message, separators=(",", ":"), allow_nan=False)
            return SsePacketSerializer.s_Frame(SpectrumStreamConstants.EVENT_NAME, data_json, seq)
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
            body = {
                "nodes": [SsePacketSerializer.c_Sanitize(event.m_to_dict()) for event in events]
            }
            data_json = json.dumps(body, separators=(",", ":"), allow_nan=False)
            return SsePacketSerializer.s_Frame(
                VadHookConstants.SNAPSHOT_EVENT_NAME, data_json, None
            )
        except Exception:
            return b""
        finally:
            pass
