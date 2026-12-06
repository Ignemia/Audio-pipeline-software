"""Graph rewires, audition, hydration and calibration run on the DSP worker (M12 review finding 1).

Extends the Part 3a single-writer harness: every HTTP path that mutates live DSP or graph state
while audio flows must execute on the DSP worker thread, and must still run inline when stopped.
"""

import time
from pathlib import Path

import pytest

from src.api.controllers import ApiResponseKeys
from src.audio import AudioEngineConstants
from src.dsp_graph import (
    AudioGraphService,
    AudioPipelineService,
    AuditionShadowPool,
    GraphConstants,
)
from src.dsp_nodes.gate import NoiseGateNode
from tests.test_api.test_live_node_updates_api import (
    LiveAudioFeeder,
    LiveUpdateTestConstants,
    ThreadSpy,
)
from tests.test_api.test_m11_gate_api import M11GateApiHarness


class LiveGraphSpyKeys:
    """Names of the spied mutation entry points and the HTTP paths that reach them."""

    EDGES: str = "edges"
    CYCLE: str = "cycle"
    AUDITION: str = "audition"
    SHADOW_RESET: str = "shadow_reset"
    CALIBRATION: str = "calibration"
    SETTINGS: str = "settings"


class LiveTopologyPayloads:
    """Valid and cyclic edge sets used to rewire the graph while audio flows."""

    @classmethod
    def edge(cls, source: str, target: str) -> dict[str, str]:
        return {
            LiveUpdateTestConstants.FROM_KEY: source,
            LiveUpdateTestConstants.TO_KEY: target,
            LiveUpdateTestConstants.TO_PIN_KEY: LiveUpdateTestConstants.PIN_IN,
        }

    @classmethod
    def chain(cls, middle_node: str, middle_id: str) -> dict[str, object]:
        return {
            LiveUpdateTestConstants.ACTIVE_NODES_KEY: [
                GraphConstants.INPUT_NODE_ID,
                middle_id,
                GraphConstants.OUTPUT_NODE_ID,
            ],
            LiveUpdateTestConstants.EDGES_KEY: [
                cls.edge(LiveUpdateTestConstants.INPUT_NODE, middle_node),
                cls.edge(middle_node, LiveUpdateTestConstants.OUTPUT_NODE),
            ],
        }

    @classmethod
    def aec_chain(cls) -> dict[str, object]:
        return cls.chain(LiveUpdateTestConstants.AEC_NODE, LiveUpdateTestConstants.AEC_ID)

    @classmethod
    def gate_chain(cls) -> dict[str, object]:
        return cls.chain(LiveUpdateTestConstants.GATE_NODE, LiveUpdateTestConstants.GATE_ID)

    @classmethod
    def cyclic(cls) -> dict[str, object]:
        return {
            LiveUpdateTestConstants.EDGES_KEY: [
                cls.edge(LiveUpdateTestConstants.GATE_NODE, LiveUpdateTestConstants.AEC_NODE),
                cls.edge(LiveUpdateTestConstants.AEC_NODE, LiveUpdateTestConstants.GATE_NODE),
            ],
        }

    @classmethod
    def audition(cls, node_ids: list[str]) -> dict[str, object]:
        return {LiveUpdateTestConstants.SELECTED_IDS_KEY: node_ids}


class TestLiveGraphAndAuditionCommandsApi:
    """Edge rewires, audition switches, hydration and calibration use the single-writer path."""

    EXPECTED_CODES: dict[str, int] = {
        LiveGraphSpyKeys.EDGES: LiveUpdateTestConstants.HTTP_OK,
        LiveGraphSpyKeys.CYCLE: LiveUpdateTestConstants.HTTP_BAD_REQUEST,
        LiveGraphSpyKeys.AUDITION: LiveUpdateTestConstants.HTTP_OK,
        LiveGraphSpyKeys.CALIBRATION: LiveUpdateTestConstants.HTTP_OK,
        LiveGraphSpyKeys.SETTINGS: LiveUpdateTestConstants.HTTP_OK,
    }

    @classmethod
    def _install_spies(cls, monkeypatch: pytest.MonkeyPatch) -> dict[str, ThreadSpy]:
        targets = {
            LiveGraphSpyKeys.EDGES: (AudioGraphService, "m_replace_edges"),
            LiveGraphSpyKeys.AUDITION: (AudioPipelineService, "m_set_audition_selection"),
            LiveGraphSpyKeys.SHADOW_RESET: (AuditionShadowPool, "m_reset_all"),
            LiveGraphSpyKeys.CALIBRATION: (NoiseGateNode, "m_start_calibration"),
        }
        spies: dict[str, ThreadSpy] = {}
        for key, (owner, attr) in targets.items():
            spies[key] = ThreadSpy()
            spies[key].install(monkeypatch, owner, attr)
        return spies

    @classmethod
    def _exercise_http_paths(cls, h: M11GateApiHarness) -> dict[str, int]:
        codes: dict[str, int] = {}
        codes[LiveGraphSpyKeys.EDGES], _ = h.request_json(
            "POST", LiveUpdateTestConstants.GRAPH_EDGES_PATH, LiveTopologyPayloads.aec_chain()
        )
        codes[LiveGraphSpyKeys.CYCLE], _ = h.request_json(
            "POST", LiveUpdateTestConstants.GRAPH_EDGES_PATH, LiveTopologyPayloads.cyclic()
        )
        codes[LiveGraphSpyKeys.AUDITION], _ = h.request_json(
            "POST",
            LiveUpdateTestConstants.AUDITION_PATH,
            LiveTopologyPayloads.audition([LiveUpdateTestConstants.AEC_ID]),
        )
        codes[LiveGraphSpyKeys.CALIBRATION], _ = h.request_json(
            "POST",
            LiveUpdateTestConstants.CALIBRATE_PATH,
            {LiveUpdateTestConstants.CAL_DURATION_KEY: LiveUpdateTestConstants.CAL_DURATION_MS},
        )
        _, resp = h.request_json("GET", LiveUpdateTestConstants.SETTINGS_PATH)
        doc = resp["data"][ApiResponseKeys.SETTINGS]
        codes[LiveGraphSpyKeys.SETTINGS], _ = h.request_json(
            "PUT", LiveUpdateTestConstants.SETTINGS_PATH, {ApiResponseKeys.SETTINGS: doc}
        )
        return codes

    def test_graph_audition_calibration_and_hydration_run_on_the_worker(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        spies = self._install_spies(monkeypatch)
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.engine.m_start().m_is_ok()
            for spy in spies.values():
                spy.thread_names.clear()

            assert self._exercise_http_paths(h) == self.EXPECTED_CODES

            worker = AudioEngineConstants.WORKER_THREAD_NAME
            edge_threads = spies[LiveGraphSpyKeys.EDGES].thread_names
            assert len(edge_threads) >= LiveUpdateTestConstants.MIN_EDGE_COMMANDS
            assert set(edge_threads) == {worker}
            assert spies[LiveGraphSpyKeys.AUDITION].thread_names == [worker] * (
                LiveUpdateTestConstants.HYDRATE_AUDITION_COMMANDS
            )
            assert spies[LiveGraphSpyKeys.SHADOW_RESET].thread_names == [worker]
            assert spies[LiveGraphSpyKeys.CALIBRATION].thread_names == [worker]
            assert h.engine.m_get_dsp_error_count() == 0, h.engine.m_get_last_dsp_error()
        finally:
            h.shutdown()

    def test_stopped_engine_runs_the_same_commands_inline(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        spies = self._install_spies(monkeypatch)
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            for spy in spies.values():
                spy.thread_names.clear()

            assert self._exercise_http_paths(h) == self.EXPECTED_CODES

            worker = AudioEngineConstants.WORKER_THREAD_NAME
            for key, spy in spies.items():
                assert spy.thread_names, key
                assert worker not in spy.thread_names, key
            plan_ids = h.graph.m_get_active_plan().m_get_ordered_ids()
            assert LiveUpdateTestConstants.AEC_ID in plan_ids
            assert LiveUpdateTestConstants.GATE_ID not in plan_ids
        finally:
            h.shutdown()

    def test_rejected_cycle_and_unknown_audition_leave_state_unchanged_while_running(
        self, tmp_path: Path
    ) -> None:
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.engine.m_start().m_is_ok()
            code, _ = h.request_json(
                "POST", LiveUpdateTestConstants.GRAPH_EDGES_PATH, LiveTopologyPayloads.aec_chain()
            )
            assert code == LiveUpdateTestConstants.HTTP_OK
            plan_before = h.graph.m_get_active_plan().m_get_ordered_ids()
            selection_before = h.pipeline.m_get_audition_selection()

            code, resp = h.request_json(
                "POST", LiveUpdateTestConstants.GRAPH_EDGES_PATH, LiveTopologyPayloads.cyclic()
            )
            assert code == LiveUpdateTestConstants.HTTP_BAD_REQUEST
            assert resp["success"] is False
            assert h.graph.m_get_active_plan().m_get_ordered_ids() == plan_before

            code, _ = h.request_json(
                "POST",
                LiveUpdateTestConstants.AUDITION_PATH,
                LiveTopologyPayloads.audition([LiveUpdateTestConstants.GHOST_NODE]),
            )
            assert code == LiveUpdateTestConstants.HTTP_BAD_REQUEST
            assert h.pipeline.m_get_audition_selection() == selection_before
        finally:
            h.shutdown()

    def test_rewiring_audition_and_hydration_under_load_never_cost_dsp_blocks(
        self, tmp_path: Path
    ) -> None:
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        feeder = LiveAudioFeeder(h)
        try:
            assert h.engine.m_start().m_is_ok()
            feeder.start()
            blocks_before = h.engine.m_get_blocks_processed()
            _, resp = h.request_json("GET", LiveUpdateTestConstants.SETTINGS_PATH)
            doc = resp["data"][ApiResponseKeys.SETTINGS]

            chains = (LiveTopologyPayloads.gate_chain(), LiveTopologyPayloads.aec_chain())
            auditions = (
                [LiveUpdateTestConstants.GATE_ID],
                [LiveUpdateTestConstants.AEC_ID],
                [GraphConstants.OUTPUT_NODE_ID],
            )
            codes: set[int] = set()
            deadline = time.monotonic() + LiveUpdateTestConstants.GRAPH_STRESS_S
            step = 0
            while time.monotonic() < deadline:
                code, _ = h.request_json(
                    "POST",
                    LiveUpdateTestConstants.GRAPH_EDGES_PATH,
                    chains[step % len(chains)],
                )
                codes.add(code)
                code, _ = h.request_json(
                    "POST",
                    LiveUpdateTestConstants.AUDITION_PATH,
                    LiveTopologyPayloads.audition(auditions[step % len(auditions)]),
                )
                codes.add(code)
                if step % len(auditions) == 0:
                    code, _ = h.request_json(
                        "PUT",
                        LiveUpdateTestConstants.SETTINGS_PATH,
                        {ApiResponseKeys.SETTINGS: doc},
                    )
                    codes.add(code)
                step += 1

            assert codes == {LiveUpdateTestConstants.HTTP_OK}
            assert h.engine.m_get_blocks_processed() > blocks_before
            worker = h.engine.m_worker_thread
            assert worker is not None and worker.is_alive()
            assert h.engine.m_get_dsp_error_count() == 0, h.engine.m_get_last_dsp_error()
        finally:
            feeder.stop()
            h.shutdown()
