"""Graph rewires, audition, hydration and calibration run on the DSP worker (M12 review #1)."""

import time
from pathlib import Path

import pytest

from src.api import ApiResponseKeys
from src.audio import AudioEngineConstants
from src.config import SettingsJsonKeys
from src.dsp_core import AudioNode
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionSelection,
    AuditionShadowPool,
    GraphConstants,
)
from src.dsp_nodes.gate import NoiseGateNode
from tests.support.live_audio_feeder import LiveAudioFeeder
from tests.support.live_graph_spy_keys import LiveGraphSpyKeys
from tests.support.live_topology_payloads import LiveTopologyPayloads
from tests.support.live_update_test_constants import LiveUpdateTestConstants
from tests.support.m11_gate_api_harness import M11GateApiHarness
from tests.support.thread_spy import ThreadSpy


class TestLiveGraphAndAuditionCommandsApi:
    """Edge rewires, audition switches, hydration and calibration use single-writer path."""

    EXPECTED_CODES: dict[str, int] = {
        LiveGraphSpyKeys.EDGES: LiveUpdateTestConstants.HTTP_OK,
        LiveGraphSpyKeys.CYCLE: LiveUpdateTestConstants.HTTP_BAD_REQUEST,
        LiveGraphSpyKeys.AUDITION: LiveUpdateTestConstants.HTTP_OK,
        LiveGraphSpyKeys.CALIBRATION: LiveUpdateTestConstants.HTTP_OK,
        LiveGraphSpyKeys.SETTINGS: LiveUpdateTestConstants.HTTP_OK,
    }

    @classmethod
    def c_InstallSpies(cls, monkeypatch: pytest.MonkeyPatch) -> dict[str, ThreadSpy]:
        """Attach ThreadSpy hooks to edge replace, audition select, shadow reset, calibration."""
        try:
            targets = {
                LiveGraphSpyKeys.EDGES: (AudioGraphService, "m_replace_edges"),
                LiveGraphSpyKeys.AUDITION: (AudioPipelineService, "m_set_audition_selection"),
                LiveGraphSpyKeys.SHADOW_RESET: (AuditionShadowPool, "m_reset_all"),
                LiveGraphSpyKeys.CALIBRATION: (NoiseGateNode, "m_start_calibration"),
            }
            spies: dict[str, ThreadSpy] = {}
            for key, (owner, attr) in targets.items():
                spies[key] = ThreadSpy()
                spies[key].m_install(monkeypatch, owner, attr)
            return spies
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_ExerciseHttpPaths(cls, h: M11GateApiHarness) -> dict[str, int]:
        """Issue graph, cycle, audition, calibration, and settings PUT requests."""
        try:
            codes: dict[str, int] = {}
            codes[LiveGraphSpyKeys.EDGES], _ = h.m_request_json(
                "POST",
                LiveUpdateTestConstants.GRAPH_EDGES_PATH,
                LiveTopologyPayloads.c_AecChain(),
            )
            codes[LiveGraphSpyKeys.CYCLE], _ = h.m_request_json(
                "POST",
                LiveUpdateTestConstants.GRAPH_EDGES_PATH,
                LiveTopologyPayloads.c_Cyclic(),
            )
            codes[LiveGraphSpyKeys.AUDITION], _ = h.m_request_json(
                "POST",
                LiveUpdateTestConstants.AUDITION_PATH,
                LiveTopologyPayloads.c_Audition([LiveUpdateTestConstants.AEC_ID]),
            )
            codes[LiveGraphSpyKeys.CALIBRATION], _ = h.m_request_json(
                "POST",
                LiveUpdateTestConstants.CALIBRATE_PATH,
                {
                    LiveUpdateTestConstants.CAL_DURATION_KEY: (
                        LiveUpdateTestConstants.CAL_DURATION_MS
                    )
                },
            )
            _, resp = h.m_request_json("GET", LiveUpdateTestConstants.SETTINGS_PATH)
            doc = resp["data"][ApiResponseKeys.SETTINGS]
            codes[LiveGraphSpyKeys.SETTINGS], _ = h.m_request_json(
                "PUT", LiveUpdateTestConstants.SETTINGS_PATH, {ApiResponseKeys.SETTINGS: doc}
            )
            return codes
        except Exception:
            raise
        finally:
            pass

    def test_graph_audition_calibration_and_hydration_run_on_the_worker(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Verify live HTTP graph/audition/calibration/settings mutations run on worker."""
        spies = self.c_InstallSpies(monkeypatch)
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_engine.m_start().m_is_ok()
            for spy in spies.values():
                spy.m_thread_names.clear()

            assert self.c_ExerciseHttpPaths(h) == self.EXPECTED_CODES

            worker = AudioEngineConstants.WORKER_THREAD_NAME
            edge_threads = spies[LiveGraphSpyKeys.EDGES].m_thread_names
            assert len(edge_threads) >= LiveUpdateTestConstants.MIN_EDGE_COMMANDS
            assert set(edge_threads) == {worker}
            assert spies[LiveGraphSpyKeys.AUDITION].m_thread_names == [worker] * (
                LiveUpdateTestConstants.HYDRATE_AUDITION_COMMANDS
            )
            assert spies[LiveGraphSpyKeys.SHADOW_RESET].m_thread_names == [worker]
            assert spies[LiveGraphSpyKeys.CALIBRATION].m_thread_names == [worker]
            assert h.m_engine.m_get_dsp_error_count() == 0, h.m_engine.m_get_last_dsp_error()
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_stopped_engine_runs_the_same_commands_inline(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Verify stopped engine executes graph/audition/calibration mutations inline."""
        spies = self.c_InstallSpies(monkeypatch)
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            for spy in spies.values():
                spy.m_thread_names.clear()

            assert self.c_ExerciseHttpPaths(h) == self.EXPECTED_CODES

            worker = AudioEngineConstants.WORKER_THREAD_NAME
            for key, spy in spies.items():
                assert spy.m_thread_names, key
                assert worker not in spy.m_thread_names, key
            plan_ids = h.m_graph.m_get_active_plan().m_get_ordered_ids()
            assert LiveUpdateTestConstants.AEC_ID in plan_ids
            assert LiveUpdateTestConstants.GATE_ID not in plan_ids
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_rejected_cycle_and_unknown_audition_leave_state_unchanged_while_running(
        self, tmp_path: Path
    ) -> None:
        """Verify rejected cyclic graph or invalid audition leaves live selection unchanged."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.m_engine.m_start().m_is_ok()
            code, _ = h.m_request_json(
                "POST",
                LiveUpdateTestConstants.GRAPH_EDGES_PATH,
                LiveTopologyPayloads.c_AecChain(),
            )
            assert code == LiveUpdateTestConstants.HTTP_OK
            plan_before = h.m_graph.m_get_active_plan().m_get_ordered_ids()
            selection_before = h.m_pipeline.m_get_audition_selection()

            code, resp = h.m_request_json(
                "POST",
                LiveUpdateTestConstants.GRAPH_EDGES_PATH,
                LiveTopologyPayloads.c_Cyclic(),
            )
            assert code == LiveUpdateTestConstants.HTTP_BAD_REQUEST
            assert resp["success"] is False
            assert h.m_graph.m_get_active_plan().m_get_ordered_ids() == plan_before

            code, _ = h.m_request_json(
                "POST",
                LiveUpdateTestConstants.AUDITION_PATH,
                LiveTopologyPayloads.c_Audition([LiveUpdateTestConstants.GHOST_NODE]),
            )
            assert code == LiveUpdateTestConstants.HTTP_BAD_REQUEST
            assert h.m_pipeline.m_get_audition_selection() == selection_before
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_rewiring_audition_and_hydration_under_load_never_cost_dsp_blocks(
        self, tmp_path: Path
    ) -> None:
        """Verify concurrent graph rewire/audition/hydration under load drops zero blocks."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        feeder = LiveAudioFeeder(h)
        try:
            assert h.m_engine.m_start().m_is_ok()
            feeder.m_start()
            blocks_before = h.m_engine.m_get_blocks_processed()
            _, resp = h.m_request_json("GET", LiveUpdateTestConstants.SETTINGS_PATH)
            doc = resp["data"][ApiResponseKeys.SETTINGS]

            chains = (LiveTopologyPayloads.c_GateChain(), LiveTopologyPayloads.c_AecChain())
            auditions = (
                [LiveUpdateTestConstants.GATE_ID],
                [LiveUpdateTestConstants.AEC_ID],
                [GraphConstants.OUTPUT_NODE_ID],
            )
            codes: set[int] = set()
            deadline = time.monotonic() + LiveUpdateTestConstants.GRAPH_STRESS_S
            step = 0
            while time.monotonic() < deadline:
                code, _ = h.m_request_json(
                    "POST",
                    LiveUpdateTestConstants.GRAPH_EDGES_PATH,
                    chains[step % len(chains)],
                )
                codes.add(code)
                code, _ = h.m_request_json(
                    "POST",
                    LiveUpdateTestConstants.AUDITION_PATH,
                    LiveTopologyPayloads.c_Audition(auditions[step % len(auditions)]),
                )
                codes.add(code)
                if step % len(auditions) == 0:
                    code, _ = h.m_request_json(
                        "PUT",
                        LiveUpdateTestConstants.SETTINGS_PATH,
                        {ApiResponseKeys.SETTINGS: doc},
                    )
                    codes.add(code)
                step += 1

            assert codes == {LiveUpdateTestConstants.HTTP_OK}
            assert h.m_engine.m_get_blocks_processed() > blocks_before
            worker = h.m_engine.m_worker_thread
            assert worker is not None and worker.is_alive()
            assert h.m_engine.m_get_dsp_error_count() == 0, h.m_engine.m_get_last_dsp_error()
        except Exception:
            raise
        finally:
            feeder.m_stop()
            h.m_shutdown()

    def test_solo_clones_are_never_built_on_the_dsp_worker(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Clicks and loaded settings build the preview clones on their own thread."""
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        feeder = LiveAudioFeeder(h)
        builds = ThreadSpy()
        gate, aec = LiveUpdateTestConstants.GATE_ID, LiveUpdateTestConstants.AEC_ID
        try:
            assert h.m_engine.m_start().m_is_ok()
            feeder.m_start()
            builds.m_install(monkeypatch, AudioNode, "__init__")
            code, _ = h.m_request_json(
                "POST",
                LiveUpdateTestConstants.AUDITION_PATH,
                LiveTopologyPayloads.c_Audition([gate]),
            )
            assert code == LiveUpdateTestConstants.HTTP_OK
            built_by_click = len(builds.m_thread_names)
            _, resp = h.m_request_json("GET", LiveUpdateTestConstants.SETTINGS_PATH)
            doc = resp["data"][ApiResponseKeys.SETTINGS]
            wanted = AuditionSelection.s_FromNodeIds([aec])
            doc[SettingsJsonKeys.GRAPH][SettingsJsonKeys.AUDITION] = wanted.m_to_dict()
            code, _ = h.m_request_json(
                "PUT",
                LiveUpdateTestConstants.SETTINGS_PATH,
                {ApiResponseKeys.SETTINGS: doc},
            )
            assert code == LiveUpdateTestConstants.HTTP_OK
            assert h.m_pipeline.m_get_audition_selection() == wanted
            blocks = h.m_engine.m_get_blocks_processed()
            deadline = time.monotonic() + LiveUpdateTestConstants.BLOCK_WAIT_S
            while (
                h.m_engine.m_get_blocks_processed() < blocks + 5 and time.monotonic() < deadline
            ):
                time.sleep(LiveUpdateTestConstants.FEED_SLEEP_S)
            assert h.m_engine.m_get_blocks_processed() >= blocks + 5
            assert 0 < built_by_click < len(builds.m_thread_names)
            assert AudioEngineConstants.WORKER_THREAD_NAME not in builds.m_thread_names
            assert h.m_engine.m_get_dsp_error_count() == 0, h.m_engine.m_get_last_dsp_error()
        except Exception:
            raise
        finally:
            feeder.m_stop()
            h.m_shutdown()
