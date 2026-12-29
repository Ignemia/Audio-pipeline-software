"""What fails beside a request is told in its answer instead of being dropped."""

from pathlib import Path

import pytest

from src.api import ControllerConstants, HttpControlServerService, TelemetryStreamService
from src.dsp_core import ServiceResult
from tests.support.api_harness import ApiHarness
from tests.support.fake_telemetry_source import FakeTelemetrySource
from tests.support.output_routing_rig import OutputRoutingRig

ECHO_CHAIN: dict[str, object] = {
    "edges": [
        {"source_id": "input", "target_id": "aec"},
        {"source_id": "aec", "target_id": "output"},
    ]
}


class TestFailedSideResultsApi:
    """The request itself succeeds, so only the message can say it."""

    @pytest.mark.parametrize(
        ("method", "path", "payload"),
        [
            ("POST", "/api/graph/edges", ECHO_CHAIN),
            ("PUT", "/api/nodes/aec", {"bypassed": False}),
            ("POST", "/api/audition", {"selected_node_ids": ["aec"]}),
        ],
    )
    def test_speaker_capture_that_does_not_start(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        method: str,
        path: str,
        payload: dict[str, object],
    ) -> None:
        """The echo canceller has no reference signal; the change is live all the same."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_engine.m_start().m_is_ok()
            monkeypatch.setattr(
                h.m_loopback_service,
                "m_start_capture",
                lambda *_args, **_kwargs: ServiceResult.s_Err("no speakers", data=False),
            )

            code, reply = h.m_request_json(method, path, payload)

            assert code == 200, reply
            warning = ControllerConstants.WARN_SPEAKER_CAPTURE.format("no speakers")
            assert warning in str(reply["message"])
            if path == "/api/nodes/aec":  # the page shows it in a toast
                assert reply["data"]["warning"] == warning
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_outputs_that_are_not_set_up_again(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """After a settings reset, a full save, a new buffer size and a new destination."""
        try:
            rig = OutputRoutingRig()
            engine_api = rig.m_build_engine_ctrl()
            reset = rig.m_settings.m_reset_settings({}, {})
            assert ControllerConstants.WARN_OUTPUTS not in reset.m_get_message()
            monkeypatch.setattr(rig.m_routing, "m_apply_master", lambda: False)

            answers = (
                rig.m_settings.m_reset_settings({}, {}),
                rig.m_apply.m_replace({"ui": {}}),
                engine_api.m_update_global({}, {"buffer": 1024}),
                rig.m_ctrl.m_put_routing({}, {"master_output_device": rig.CABLE}),
            )

            for answer in answers:
                assert answer.m_is_ok(), answer.m_get_message()
                assert ControllerConstants.WARN_OUTPUTS in answer.m_get_message()
                data = answer.m_get_data()  # the page shows only the warning in here
                assert data is not None and data["warning"] == ControllerConstants.WARN_OUTPUTS
        except Exception:
            raise
        finally:
            pass

    def test_stream_that_does_not_start(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The page works without it, but the start says which stream is missing."""
        try:
            stream = TelemetryStreamService(source=FakeTelemetrySource(fresh=False))
            monkeypatch.setattr(stream, "m_start", lambda: False)
            server = HttpControlServerService(port=0, webapp_dir=tmp_path, streams=(stream,))

            started = server.m_start()

            assert started.m_is_ok()
            assert stream.m_get_route() in started.m_get_message()
            assert server.m_stop().m_is_ok()
        except Exception:
            raise
        finally:
            pass
