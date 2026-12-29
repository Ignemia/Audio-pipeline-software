"""A part that cannot be read gives an error answer, never an empty success."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from src.api import VadHealthReporter
from src.api.api_response_keys import ApiResponseKeys
from src.api.sse_client_registry import SseClientRegistry
from src.audio import DeviceDiscoveryService, HardwareOutputBus
from src.dsp_core import AudioNode, IVoiceActivitySource
from src.dsp_inference import ModelAssetSpec
from tests.support.api_harness import ApiHarness


class TestUnreadablePartsApi:
    """An empty answer with 200 shows as "no devices" or a healthy detector on the page."""

    @pytest.fixture(autouse=True)
    def m_serve(self, tmp_path: Path) -> Iterator[bool]:
        """One server per test."""
        started = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            self.m_harness: ApiHarness = started
            yield True
        except Exception:
            raise
        finally:
            started.m_shutdown()

    @staticmethod
    def c_Break(*_args: object, **_kwargs: object) -> object:
        """Fail like a part that is gone."""
        try:
            raise OSError("part is gone")
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("path", "part", "method"),
        [
            ("/api/devices", DeviceDiscoveryService, "m_get_input_devices"),
            ("/api/output-routing", HardwareOutputBus, "m_get_status_dict"),
            ("/api/models", ModelAssetSpec, "m_to_dict"),
            ("/api/nodes/gate", AudioNode, "m_get_config_mode"),
        ],
    )
    def test_the_answer_is_an_error_with_the_reason(
        self, monkeypatch: pytest.MonkeyPatch, path: str, part: type, method: str
    ) -> None:
        """Status 500 and the cause in the message."""
        try:
            assert self.m_harness.m_request_json("GET", path)[0] == 200
            monkeypatch.setattr(part, method, self.c_Break)
            code, reply = self.m_harness.m_request_json("GET", path)
            assert code == 500 and "part is gone" in reply["message"]
        except Exception:
            raise
        finally:
            pass

    def test_stream_status_that_cannot_be_read_is_an_error(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The speech hook and the telemetry stream do not answer with an empty status."""
        try:
            monkeypatch.setattr(SseClientRegistry, "m_get_client_count", self.c_Break)
            for path in ("/api/hooks/vad/status", "/api/telemetry/stream/status"):
                code, reply = self.m_harness.m_request_json("GET", path)
                assert code == 500 and "part is gone" in reply["message"], path
        except Exception:
            raise
        finally:
            pass

    def test_a_detector_that_cannot_be_read_counts_as_a_fault(self) -> None:
        """The health answer keeps coming and does not call the detector healthy."""
        try:

            def Broken_Provider() -> list[IVoiceActivitySource]:
                """Fail where the reporter asks for the detectors."""
                try:
                    raise OSError("part is gone")
                except Exception:
                    raise
                finally:
                    pass

            answer = VadHealthReporter(Broken_Provider).m_get_vad_dict()
            assert answer[ApiResponseKeys.ANY_FAULT] is True
        except Exception:
            raise
        finally:
            pass
