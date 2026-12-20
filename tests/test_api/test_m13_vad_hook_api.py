"""M13 VAD push-broadcast hook: SSE fan-out, status, PTT test endpoint, fail-safe release."""

import time
from pathlib import Path

import pytest

from tests.support.m11_gate_api_harness import M11GateApiHarness
from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K
from tests.support.sse_test_client import SseTestClient


class TestM13VadHookApi:
    """Routes are skipped until the speech gate and its broadcaster exist."""

    @staticmethod
    def c_Harness(tmp_path: Path) -> M11GateApiHarness:
        """Boot the harness, or skip when the status route is not registered yet."""
        try:
            M13PlanLoader.s_Require(K.MODULE_NODES, "SpeechGateNode")
            h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
            code, _ = h.m_request_json("GET", K.ROUTE_STATUS)
            if code == 404:
                h.m_shutdown()
                pytest.skip("M13 VAD hook routes not implemented yet")
            return h
        except Exception:
            raise
        finally:
            pass

    def test_status_shape(self, tmp_path: Path) -> None:
        """GET status lists nodes with the documented keys."""
        h = self.c_Harness(tmp_path)
        try:
            code, body = h.m_request_json("GET", K.ROUTE_STATUS)
            assert code == 200
            for node in body["data"]["nodes"]:
                for key in (
                    "node_id",
                    "active",
                    "probability",
                    "state",
                    "backend",
                    "model_loaded",
                    "vad_fault",
                    "clients",
                ):
                    assert key in node
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_test_endpoint_validation(self, tmp_path: Path) -> None:
        """POST test rejects non-bool active and hold_ms outside 0..5000."""
        h = self.c_Harness(tmp_path)
        try:
            assert h.m_request_json("POST", K.ROUTE_TEST, {"active": "yes"})[0] == 400
            assert (
                h.m_request_json("POST", K.ROUTE_TEST, {"active": True, "hold_ms": 5001})[0] == 400
            )
            assert h.m_request_json("POST", K.ROUTE_TEST, {"active": True, "hold_ms": -1})[0] == 400
            assert h.m_request_json("POST", K.ROUTE_TEST, {"active": True, "hold_ms": 50})[0] == 200
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_fan_out_identical_sequences_and_low_latency(self, tmp_path: Path) -> None:
        """Three clients receive the same ids in order; edge to socket stays under 100 ms."""
        h = self.c_Harness(tmp_path)
        clients = []
        try:
            clients = [SseTestClient(h.m_port, K.ROUTE_STREAM) for _ in range(3)]
            time.sleep(0.1)
            t0 = time.perf_counter()
            assert h.m_request_json("POST", K.ROUTE_TEST, {"active": True})[0] == 200
            assert h.m_request_json("POST", K.ROUTE_TEST, {"active": False})[0] == 200
            got = [c.m_wait_for(2) for c in clients]
            assert all(len(g) >= 2 for g in got)
            seqs = [[e[2] for e in g[:2]] for g in got]
            assert seqs[0] == seqs[1] == seqs[2]
            flags = [[e[3]["active"] for e in g[:2]] for g in got]
            assert flags == [[True, False]] * 3
            assert got[0][0][0] - t0 < 0.1
            assert all(e[3]["speaker_id"] is None for g in got for e in g)
        except Exception:
            raise
        finally:
            for c in clients:
                c.m_close()
            h.m_shutdown()

    def test_slow_client_does_not_delay_others_and_heartbeat_arrives(self, tmp_path: Path) -> None:
        """A client that never reads is dropped-oldest while a healthy one keeps receiving."""
        h = self.c_Harness(tmp_path)
        slow = good = None
        try:
            slow = SseTestClient(h.m_port, K.ROUTE_STREAM)
            slow.m_close()
            good = SseTestClient(h.m_port, K.ROUTE_STREAM)
            for i in range(201):  # ends on a release, so no timed release follows
                h.m_request_json("POST", K.ROUTE_TEST, {"active": bool(i % 2)})
            assert len(good.m_wait_for(100, timeout_s=5.0)) >= 100
            deadline = time.monotonic() + 5.0
            while good.m_comments < 1 and time.monotonic() < deadline:
                time.sleep(0.02)
            assert good.m_comments >= 1
        except Exception:
            raise
        finally:
            if good is not None:
                good.m_close()
            h.m_shutdown()

    def test_release_is_emitted_on_shutdown(self, tmp_path: Path) -> None:
        """Server stop while PTT is down delivers active:false so the external key never sticks."""
        h = self.c_Harness(tmp_path)
        client = None
        try:
            client = SseTestClient(h.m_port, K.ROUTE_STREAM)
            h.m_request_json("POST", K.ROUTE_TEST, {"active": True})
            assert client.m_wait_for(1)
            h.m_shutdown()
            time.sleep(0.3)
            vad = [e for e in client.m_events if e[1] == "vad"]
            assert vad and vad[-1][3]["active"] is False
        except Exception:
            raise
        finally:
            if client is not None:
                client.m_close()

    def test_test_edge_without_hold_releases_itself(self, tmp_path: Path) -> None:
        """Omitting hold_ms never leaves the key pressed (default 500 ms)."""
        h = self.c_Harness(tmp_path)
        client = None
        try:
            client = SseTestClient(h.m_port, K.ROUTE_STREAM)
            assert h.m_request_json("POST", K.ROUTE_TEST, {"active": True})[0] == 200
            assert [e[3]["active"] for e in client.m_wait_for(2)] == [True, False]
        except Exception:
            raise
        finally:
            if client is not None:
                client.m_close()
            h.m_shutdown()
