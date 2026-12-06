"""Live node updates over HTTP never race the DSP worker (Task 12-002B Part 3a regression)."""

import time
from pathlib import Path

import pytest

from src.api import ApiResponseKeys, EngineControlController, GraphController
from src.audio import AudioEngineConstants
from src.config import SettingsRuntimeHydrator
from src.dsp_graph import GraphConstants
from tests.support.live_audio_feeder import LiveAudioFeeder
from tests.support.live_update_test_constants import LiveUpdateTestConstants
from tests.support.m11_gate_api_harness import M11GateApiHarness
from tests.support.thread_spy import ThreadSpy


class TestLiveNodeUpdatesApi:
    """HTTP node updates are applied by the DSP worker between blocks, never mid-block."""

    @classmethod
    def c_Hammer(
        cls,
        h: M11GateApiHarness,
        node_id: str,
        sequence: tuple[dict[str, object], ...],
        seconds: float,
    ) -> set[int]:
        """Repeatedly PUT preview parameter updates to ``node_id`` for ``seconds``."""
        try:
            codes: set[int] = set()
            deadline = time.monotonic() + seconds
            while time.monotonic() < deadline:
                for params in sequence:
                    code, _ = h.m_request_json(
                        "PUT", f"/api/nodes/{node_id}", {"params": params, "preview": True}
                    )
                    codes.add(code)
            return codes
        except Exception:
            raise
        finally:
            pass

    def test_structural_limiter_and_aec_changes_never_cost_dsp_blocks(
        self, tmp_path: Path
    ) -> None:
        """Verify live structural parameter updates never throw exceptions or stall DSP blocks."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        feeder = LiveAudioFeeder(h)
        try:
            assert h.m_engine.m_start().m_is_ok()
            feeder.m_start()
            blocks_before = h.m_engine.m_get_blocks_processed()

            limiter_codes = self.c_Hammer(
                h,
                LiveUpdateTestConstants.LIMITER_ID,
                LiveUpdateTestConstants.LIMITER_SEQUENCE,
                LiveUpdateTestConstants.LIMITER_STRESS_S,
            )
            aec_codes = self.c_Hammer(
                h,
                LiveUpdateTestConstants.AEC_ID,
                LiveUpdateTestConstants.AEC_SEQUENCE,
                LiveUpdateTestConstants.AEC_STRESS_S,
            )

            assert limiter_codes == {LiveUpdateTestConstants.HTTP_OK}
            assert aec_codes == {LiveUpdateTestConstants.HTTP_OK}
            assert h.m_engine.m_get_blocks_processed() > blocks_before
            worker = h.m_engine.m_worker_thread
            assert worker is not None and worker.is_alive()
            assert h.m_engine.m_get_dsp_error_count() == 0, h.m_engine.m_get_last_dsp_error()
        except Exception:
            raise
        finally:
            feeder.m_stop()
            h.m_shutdown()

    def test_node_updates_run_on_the_worker_and_rejected_updates_roll_back(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Verify node updates run on worker thread and rejected batches leave params intact."""
        spy = ThreadSpy()
        spy.m_install(monkeypatch, GraphController, "m_apply_node_update")
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_engine.m_start().m_is_ok()
            code, _ = h.m_request_json(
                "PUT",
                f"/api/nodes/{LiveUpdateTestConstants.LIMITER_ID}",
                {"params": {"ceiling": LiveUpdateTestConstants.VALID_CEILING_DB}},
            )
            assert code == LiveUpdateTestConstants.HTTP_OK
            _, before = h.m_request_json(
                "GET", f"/api/nodes/{LiveUpdateTestConstants.LIMITER_ID}"
            )

            code, _ = h.m_request_json(
                "PUT",
                f"/api/nodes/{LiveUpdateTestConstants.LIMITER_ID}",
                {
                    "params": {
                        "ceiling": -3.0,
                        "release": LiveUpdateTestConstants.INVALID_RELEASE_MS,
                    }
                },
            )
            assert code == LiveUpdateTestConstants.HTTP_BAD_REQUEST
            _, after = h.m_request_json(
                "GET", f"/api/nodes/{LiveUpdateTestConstants.LIMITER_ID}"
            )
            assert after["data"]["params"] == before["data"]["params"]
            assert (
                after["data"]["params"]["ceiling"] == LiveUpdateTestConstants.VALID_CEILING_DB
            )
        except Exception:
            raise
        finally:
            h.m_shutdown()

        assert spy.m_thread_names == [AudioEngineConstants.WORKER_THREAD_NAME] * 2

    def test_global_mode_and_runtime_hydration_run_on_the_worker(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Verify global mode switch and settings hydration execute on worker thread."""
        mode_spy = ThreadSpy()
        hydrate_spy = ThreadSpy()
        mode_spy.m_install(monkeypatch, EngineControlController, "m_apply_global_node_settings")
        hydrate_spy.m_install(monkeypatch, SettingsRuntimeHydrator, "m_apply_node_settings")
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_engine.m_start().m_is_ok()
            hydrate_spy.m_thread_names.clear()

            code, _ = h.m_request_json(
                "PUT", "/api/global", {"app_mode": LiveUpdateTestConstants.APP_MODE_ADV}
            )
            assert code == LiveUpdateTestConstants.HTTP_OK
            assert mode_spy.m_thread_names == [AudioEngineConstants.WORKER_THREAD_NAME]

            code, resp = h.m_request_json("GET", "/api/settings")
            assert code == LiveUpdateTestConstants.HTTP_OK
            doc = resp["data"][ApiResponseKeys.SETTINGS]
            code, _ = h.m_request_json("PUT", "/api/settings", {"settings": doc})
            assert code == LiveUpdateTestConstants.HTTP_OK
            assert hydrate_spy.m_thread_names == [AudioEngineConstants.WORKER_THREAD_NAME]
            assert h.m_engine.m_get_dsp_error_count() == 0
            assert h.m_graph.m_get_node(GraphConstants.OUTPUT_NODE_ID).m_is_ok()
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_state_endpoint_reports_dsp_error_counters(self, tmp_path: Path) -> None:
        """Verify /api/state publishes incremented DSP error count and last error text."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, state = h.m_request_json("GET", "/api/state")
            assert code == LiveUpdateTestConstants.HTTP_OK
            assert state["data"][ApiResponseKeys.DSP_ERRORS] == {
                ApiResponseKeys.COUNT: 0,
                ApiResponseKeys.LAST_ERROR: "",
            }

            h.m_engine.m_record_dsp_error(ValueError(LiveUpdateTestConstants.BOOM))
            _, state = h.m_request_json("GET", "/api/state")
            assert state["data"][ApiResponseKeys.DSP_ERRORS] == {
                ApiResponseKeys.COUNT: 1,
                ApiResponseKeys.LAST_ERROR: f"ValueError: {LiveUpdateTestConstants.BOOM}",
            }
        except Exception:
            raise
        finally:
            h.m_shutdown()
