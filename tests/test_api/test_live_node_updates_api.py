"""Live node updates over HTTP never race the DSP worker (Task 12-002B Part 3a regression)."""

import time
from http import HTTPStatus
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

from src.api import ApiResponseKeys, NodeController
from src.audio import AudioEngineConstants
from src.config import (
    GlobalSettingsApplyService,
    SettingsRuntimeHydrator,
    StateStoreConstants,
)
from src.dsp_core import AudioNode, DspLog, ServiceResult
from src.dsp_graph import AudioPipelineService, GraphConstants
from tests.support.api_harness import ApiHarness
from tests.support.live_audio_feeder import LiveAudioFeeder
from tests.support.live_update_test_constants import LiveUpdateTestConstants
from tests.support.thread_spy import ThreadSpy


class TestLiveNodeUpdatesApi:
    """HTTP node updates are applied by the DSP worker between blocks, never mid-block."""

    @classmethod
    def c_Hammer(
        cls,
        h: ApiHarness,
        node_id: str,
        sequence: tuple[dict[str, object], ...],
        rounds: int,
    ) -> set[int]:
        """PUT the preview parameter updates of ``sequence`` to ``node_id``, ``rounds`` times."""
        try:
            codes: set[int] = set()
            for _ in range(rounds):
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

    def test_an_inner_failure_of_a_filter_is_told_in_plain_words(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """NEW-74: the page gets a sentence, the log the cause; the status stays 400."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        logged: list[object] = []
        refusal: ServiceResult[bool] = ServiceResult.s_Err("KeyError: 'coeffs'")
        try:
            monkeypatch.setattr(
                AudioNode, "m_apply_parameter_batch", lambda *_args, **_named: refusal
            )
            monkeypatch.setattr(
                DspLog, "s_Error", lambda *_args, **fields: logged.append(fields.get("reason"))
            )
            code, reply = h.m_request_json(
                "PUT", f"/api/nodes/{LiveUpdateTestConstants.GATE_ID}", {"enabled": True}
            )
            assert code == HTTPStatus.BAD_REQUEST
            assert reply["message"] == StateStoreConstants.MSG_NODE_FAILED
            assert logged == ["KeyError: 'coeffs'"]
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_structural_limiter_and_aec_changes_never_cost_dsp_blocks(self, tmp_path: Path) -> None:
        """Live structural updates raise nothing and every fed block is processed."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        feeder = LiveAudioFeeder(h, LiveUpdateTestConstants.REAL_TIME_BLOCK_S)
        try:
            assert h.m_engine.m_start().m_is_ok()
            feeder.m_start()

            limiter_codes = self.c_Hammer(
                h,
                LiveUpdateTestConstants.LIMITER_ID,
                LiveUpdateTestConstants.LIMITER_SEQUENCE,
                LiveUpdateTestConstants.LIMITER_ROUNDS,
            )
            aec_codes = self.c_Hammer(
                h,
                LiveUpdateTestConstants.AEC_ID,
                LiveUpdateTestConstants.AEC_SEQUENCE,
                LiveUpdateTestConstants.AEC_ROUNDS,
            )

            assert limiter_codes == {HTTPStatus.OK}
            assert aec_codes == {HTTPStatus.OK}
            assert feeder.m_stop()
            assert feeder.m_wait_until_processed() == feeder.m_get_blocks_sent() > 0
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
        spy.m_install(monkeypatch, NodeController, "m_apply_node_update")
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_engine.m_start().m_is_ok()
            code, _ = h.m_request_json(
                "PUT",
                f"/api/nodes/{LiveUpdateTestConstants.LIMITER_ID}",
                {"params": {"ceiling": LiveUpdateTestConstants.VALID_CEILING_DB}},
            )
            assert code == HTTPStatus.OK
            _, before = h.m_request_json("GET", f"/api/nodes/{LiveUpdateTestConstants.LIMITER_ID}")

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
            assert code == HTTPStatus.BAD_REQUEST
            _, after = h.m_request_json("GET", f"/api/nodes/{LiveUpdateTestConstants.LIMITER_ID}")
            assert after["data"]["params"] == before["data"]["params"]
            assert after["data"]["params"]["ceiling"] == LiveUpdateTestConstants.VALID_CEILING_DB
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
        mode_spy.m_install(monkeypatch, GlobalSettingsApplyService, "m_apply_global_node_settings")
        hydrate_spy.m_install(monkeypatch, SettingsRuntimeHydrator, "m_apply_node_settings")
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_engine.m_start().m_is_ok()
            hydrate_spy.m_thread_names.clear()

            code, _ = h.m_request_json(
                "PUT", "/api/global", {"app_mode": LiveUpdateTestConstants.APP_MODE_ADV}
            )
            assert code == HTTPStatus.OK
            assert mode_spy.m_thread_names == [AudioEngineConstants.WORKER_THREAD_NAME]

            code, resp = h.m_request_json("GET", "/api/settings")
            assert code == HTTPStatus.OK
            doc = resp["data"][ApiResponseKeys.SETTINGS]
            code, _ = h.m_request_json("PUT", "/api/settings", {"settings": doc})
            assert code == HTTPStatus.OK
            assert hydrate_spy.m_thread_names == [AudioEngineConstants.WORKER_THREAD_NAME]
            assert h.m_engine.m_get_dsp_error_count() == 0
            assert h.m_graph.m_get_node(GraphConstants.OUTPUT_NODE_ID).m_is_ok()
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_state_endpoint_reports_dsp_error_counters(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify /api/state publishes incremented DSP error count and last error text."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, state = h.m_request_json("GET", "/api/state")
            assert code == HTTPStatus.OK
            assert state["data"][ApiResponseKeys.DSP_ERRORS] == {
                ApiResponseKeys.COUNT: 0,
                ApiResponseKeys.LAST_ERROR: "",
            }

            broken = MagicMock(side_effect=ValueError(LiveUpdateTestConstants.BOOM))
            monkeypatch.setattr(AudioPipelineService, "m_process_block", broken)
            assert h.m_engine.m_start().m_is_ok()
            stream = h.m_stream_factory.m_last_stream
            assert stream is not None
            stream.m_inject_samples(np.zeros((LiveUpdateTestConstants.BLOCK, 1), np.float32))
            deadline = time.monotonic() + LiveUpdateTestConstants.BLOCK_WAIT_S
            while not h.m_engine.m_get_last_dsp_error():
                assert time.monotonic() < deadline, "the worker recorded no error"
                time.sleep(LiveUpdateTestConstants.FEED_SLEEP_S)
            _, state = h.m_request_json("GET", "/api/state")
            assert state["data"][ApiResponseKeys.DSP_ERRORS] == {
                ApiResponseKeys.COUNT: 1,
                ApiResponseKeys.LAST_ERROR: f"ValueError: {LiveUpdateTestConstants.BOOM}",
            }
        except Exception:
            raise
        finally:
            h.m_shutdown()
