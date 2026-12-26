"""Unit tests for SsePacketSerializer (WHATWG-valid Server-Sent-Events frames)."""

import json

import numpy as np

from src.api import SsePacketSerializer, TelemetryStreamConstants, TelemetryStreamPacketKeys
from src.dsp_core import VoiceActivityEvent, VoiceActivityReason, VoiceActivityState
from src.visualizer import SpectrumFrame
from tests.support.fake_spectrum_source import FakeSpectrumSource


class TestSsePacketSerializer:
    """T-M04-01: frame bytes, comments, retry preamble and the v1 telemetry envelope."""

    def test_frame_has_id_event_data_and_blank_line(self) -> None:
        """A frame carries id, event, data lines and ends with a blank line."""
        try:
            frame = SsePacketSerializer.s_Frame("telemetry", '{"a":1}', 7)
            assert frame == b'id: 7\nevent: telemetry\ndata: {"a":1}\n\n'
            assert frame.endswith(b"\n\n")
        except Exception:
            raise
        finally:
            pass

    def test_multiline_data_becomes_multiple_data_lines(self) -> None:
        """Embedded newlines must never terminate the frame early."""
        try:
            frame = SsePacketSerializer.s_Frame("telemetry", "line1\nline2\r\nline3", None)
            assert frame == b"event: telemetry\ndata: line1\ndata: line2\ndata: line3\n\n"
            assert frame.count(b"\n\n") == 1
        except Exception:
            raise
        finally:
            pass

    def test_event_name_cannot_inject_fields(self) -> None:
        """A newline inside the event name is stripped, not honoured."""
        try:
            frame = SsePacketSerializer.s_Frame("tele\nmetry", "{}", None)
            assert b"event: telemetry\n" in frame
            assert frame.count(b"\n\n") == 1
        except Exception:
            raise
        finally:
            pass

    def test_comment_and_retry_frames(self) -> None:
        """Keep-alive comment and the retry preamble match the SSE grammar."""
        try:
            assert SsePacketSerializer.s_Comment("ping") == b": ping\n\n"
            assert SsePacketSerializer.s_Comment("a\nb") == b": ab\n\n"
            assert SsePacketSerializer.s_RetryPreamble(1000) == b"retry: 1000\n\n"
        except Exception:
            raise
        finally:
            pass

    def test_telemetry_frame_wraps_snapshot_in_v1_envelope(self) -> None:
        """The data field carries the v1 envelope around the unchanged snapshot dict."""
        try:
            snap: dict[str, object] = {"output_peak_dbfs": -12.5, "total_dsp_us": 340.0}
            frame = SsePacketSerializer.s_TelemetryFrame(snap, 123456789, 42)
            text = frame.decode("utf-8")
            prefix = "id: 42\nevent: " + TelemetryStreamConstants.EVENT_NAME + "\ndata: "
            assert text.startswith(prefix)
            data_line = next(ln for ln in text.split("\n") if ln.startswith("data: "))
            env = json.loads(data_line.removeprefix("data: "))
            assert env[TelemetryStreamPacketKeys.V] == TelemetryStreamConstants.PACKET_VERSION
            assert env[TelemetryStreamPacketKeys.SEQ] == 42
            assert env[TelemetryStreamPacketKeys.T_NS] == 123456789
            assert env[TelemetryStreamPacketKeys.DATA] == snap
            assert env[TelemetryStreamPacketKeys.RTA] is None
        except Exception:
            raise
        finally:
            pass

    def test_non_finite_numbers_become_null_not_a_dropped_frame(self) -> None:
        """NaN and infinity are sent as null so the frame stays valid JSON for the browser."""
        try:
            nan, inf = float("nan"), float("inf")
            snap: dict[str, object] = {"peak": inf, "nested": {"rms": nan, "list": [1.0, -inf]}}
            frame = SsePacketSerializer.s_TelemetryFrame(snap, 5, 9)
            text = frame.decode("utf-8")
            data_line = next(ln for ln in text.split("\n") if ln.startswith("data: "))
            env = json.loads(data_line.removeprefix("data: "))
            assert env[TelemetryStreamPacketKeys.DATA] == {
                "peak": None,
                "nested": {"rms": None, "list": [1.0, None]},
            }
        except Exception:
            raise
        finally:
            pass

    def test_unserializable_packet_returns_empty_bytes(self) -> None:
        """A packet that cannot be JSON-encoded yields b'' instead of raising."""
        try:
            bad: dict[str, object] = {"x": object()}
            assert SsePacketSerializer.s_TelemetryFrame(bad, 1, 1) == b""
        except Exception:
            raise
        finally:
            pass


    def test_vad_frame_shape(self) -> None:
        """s_VadFrame emits 'event: vad', the seq as id and the full JSON payload."""
        try:
            event = VoiceActivityEvent(
                active=True,
                probability=0.91234,
                seq=7,
                state=VoiceActivityState.ACTIVE,
                reason=VoiceActivityReason.DECISION,
                backend="silero_onnx",
                timestamp_ns=5,
                node_id="speech_gate",
            )
            frame = SsePacketSerializer.s_VadFrame(event)
            lines = frame.decode().split("\n")
            assert lines[0] == "id: 7" and lines[1] == "event: vad"
            body = json.loads(lines[2][len("data: ") :])
            for key in (
                "active",
                "probability",
                "seq",
                "state",
                "reason",
                "backend",
                "timestamp_ns",
                "node_id",
                "speaker_id",
            ):
                assert key in body
            assert body["speaker_id"] is None and body["probability"] == 0.9123
        except Exception:
            raise
        finally:
            pass

    def test_snapshot_frame_has_no_id_and_lists_nodes(self) -> None:
        """The connect-time snapshot is a separate event name and carries every node."""
        try:
            event = VoiceActivityEvent(active=False, probability=0.0, seq=0, node_id="a")
            frame = SsePacketSerializer.s_VadSnapshotFrame([event, event])
            assert frame.startswith(b"event: snapshot\n")
            assert b"id:" not in frame
            data = frame.decode().split("data: ")[1].strip()
            assert len(json.loads(data)["nodes"]) == 2
        except Exception:
            raise
        finally:
            pass

    def test_spectrum_frame_has_every_key_and_rounded_levels(self) -> None:
        """The spectrum message is exactly the six keys, levels to 0.1 dB."""
        try:
            source = FakeSpectrumSource()
            picture = source.m_next_frame()
            assert picture is not None
            frame = SsePacketSerializer.s_SpectrumFrame(picture, 5)
            assert frame.startswith(b"id: 5\nevent: spectrum\ndata: ")
            assert frame.endswith(b"}\n\n")
            assert json.loads(frame.decode("utf-8").split("data: ", 1)[1]) == {
                "v": 1,
                "seq": 5,
                "active": False,
                "freqs_hz": [100.0, 1000.0],
                "before_db": [-20.0, -30.1],
                "after_db": [-14.0, -120.0],
            }
        except Exception:
            raise
        finally:
            pass

    def test_spectrum_frame_stays_valid_json_with_non_finite_values(self) -> None:
        """NaN and infinity become the level floor, so the client only ever gets numbers."""
        try:
            broken = np.array([np.nan, np.inf, -np.inf], dtype=np.float32)
            picture = SpectrumFrame(True, np.array([50.0, np.nan, 200.0]), broken, broken)
            frame = SsePacketSerializer.s_SpectrumFrame(picture, 1)
            assert b"NaN" not in frame and b"Infinity" not in frame
            body = json.loads(frame.decode("utf-8").split("data: ", 1)[1])
            assert body["before_db"] == body["after_db"] == [-120.0, -120.0, -120.0]
            assert body["freqs_hz"] == [50.0, 0.0, 200.0]
        except Exception:
            raise
        finally:
            pass
