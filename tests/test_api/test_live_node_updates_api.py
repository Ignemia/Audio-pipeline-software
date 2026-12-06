"""Live node updates over HTTP never race the DSP worker (Task 12-002B Part 3a regression)."""

import threading
import time
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.api.controllers import ApiResponseKeys, EngineControlController, GraphController
from src.audio import AudioEngineConstants
from src.config import SettingsRuntimeHydrator
from src.dsp_graph import GraphConstants
from tests.test_api.test_m11_gate_api import M11GateApiHarness


class LiveUpdateTestConstants:
    """Stress timings, block geometry, and parameter sequences that crashed the worker before."""

    BLOCK: int = 128
    SAMPLE_RATE: int = 48000
    TONE_HZ: float = 180.0
    WHISPER_AMP: float = 0.05
    SHOUT_AMP: float = 3.0
    PHRASE_BLOCKS: int = 300
    FEED_SLEEP_S: float = 0.0005
    WARMUP_S: float = 0.25
    LIMITER_STRESS_S: float = 2.5
    AEC_STRESS_S: float = 1.5
    JOIN_S: float = 3.0
    LIMITER_SEQUENCE: tuple = (
        {"lookahead": 0.5},
        {"lookahead": 5.0},
        {"holdMs": 5.0},
        {"holdMs": 0.0},
        {"reactionMode": "smooth"},
        {"reactionMode": "fast"},
        {"truePeak": False},
        {"truePeak": True},
    )
    AEC_SEQUENCE: tuple = ({"tailMs": 32.0}, {"tailMs": 256.0}, {"tailMs": 128.0})
    LIMITER_ID: str = "limiter"
    AEC_ID: str = "aec"
    HTTP_OK: int = 200
    HTTP_BAD_REQUEST: int = 400
    VALID_CEILING_DB: float = -2.0
    INVALID_RELEASE_MS: float = 9999.0
    APP_MODE_ADV: str = "adv"
    BOOM: str = "boom"
    GATE_ID: str = "gate"
    GRAPH_EDGES_PATH: str = "/api/graph/edges"
    AUDITION_PATH: str = "/api/audition"
    CALIBRATE_PATH: str = "/api/nodes/gate/calibrate"
    SETTINGS_PATH: str = "/api/settings"
    ACTIVE_NODES_KEY: str = "active_nodes"
    EDGES_KEY: str = "edges"
    SELECTED_IDS_KEY: str = "selected_node_ids"
    CAL_DURATION_KEY: str = "duration_ms"
    CAL_DURATION_MS: float = 600.0
    GRAPH_STRESS_S: float = 1.5
    GHOST_NODE: str = "ghost_node"
    INPUT_NODE: str = "node-input"
    OUTPUT_NODE: str = "node-output"
    GATE_NODE: str = "node-gate"
    AEC_NODE: str = "node-aec"
    PIN_IN: str = "pin-in"
    FROM_KEY: str = "fromNode"
    TO_KEY: str = "toNode"
    TO_PIN_KEY: str = "toPin"
    MIN_EDGE_COMMANDS: int = 3
    HYDRATE_AUDITION_COMMANDS: int = 2


class LiveAudioFeeder:
    """Feeds alternating whisper and shout blocks into the mock stream from a helper thread."""

    def __init__(self, harness: M11GateApiHarness) -> None:
        self._harness: M11GateApiHarness = harness
        self._stop: threading.Event = threading.Event()
        self._thread: threading.Thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> bool:
        self._thread.start()
        time.sleep(LiveUpdateTestConstants.WARMUP_S)
        return True

    def stop(self) -> bool:
        self._stop.set()
        self._thread.join(timeout=LiveUpdateTestConstants.JOIN_S)
        return not self._thread.is_alive()

    def _run(self) -> bool:
        stream = self._harness.stream_factory.last_stream
        assert stream is not None
        idx = 0
        while not self._stop.is_set():
            phrase = (idx // LiveUpdateTestConstants.PHRASE_BLOCKS) % 2
            amp = (
                LiveUpdateTestConstants.WHISPER_AMP
                if phrase == 0
                else LiveUpdateTestConstants.SHOUT_AMP
            )
            t = (
                np.arange(LiveUpdateTestConstants.BLOCK) + idx * LiveUpdateTestConstants.BLOCK
            ) / LiveUpdateTestConstants.SAMPLE_RATE
            block = amp * np.sin(2 * np.pi * LiveUpdateTestConstants.TONE_HZ * t)
            stream.inject_samples(block.astype(np.float32).reshape(-1, 1))
            idx += 1
            time.sleep(LiveUpdateTestConstants.FEED_SLEEP_S)
        return True


class ThreadSpy:
    """Records which thread runs a controller or hydrator method, then calls the original."""

    def __init__(self) -> None:
        self.thread_names: list[str] = []

    def install(self, monkeypatch: pytest.MonkeyPatch, owner: type, attr: str) -> bool:
        original = getattr(owner, attr)
        spy = self

        def wrapper(instance: Any, *args: Any, **kwargs: Any) -> Any:
            spy.thread_names.append(threading.current_thread().name)
            return original(instance, *args, **kwargs)

        monkeypatch.setattr(owner, attr, wrapper)
        return True


class TestLiveNodeUpdatesApi:
    """HTTP node updates are applied by the DSP worker between blocks, never mid-block."""

    @classmethod
    def _hammer(
        cls,
        h: M11GateApiHarness,
        node_id: str,
        sequence: tuple,
        seconds: float,
    ) -> set[int]:
        codes: set[int] = set()
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            for params in sequence:
                code, _ = h.request_json(
                    "PUT", f"/api/nodes/{node_id}", {"params": params, "preview": True}
                )
                codes.add(code)
        return codes

    def test_structural_limiter_and_aec_changes_never_cost_dsp_blocks(
        self, tmp_path: Path
    ) -> None:
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        feeder = LiveAudioFeeder(h)
        try:
            assert h.engine.m_start().m_is_ok()
            feeder.start()
            blocks_before = h.engine.m_get_blocks_processed()

            limiter_codes = self._hammer(
                h,
                LiveUpdateTestConstants.LIMITER_ID,
                LiveUpdateTestConstants.LIMITER_SEQUENCE,
                LiveUpdateTestConstants.LIMITER_STRESS_S,
            )
            aec_codes = self._hammer(
                h,
                LiveUpdateTestConstants.AEC_ID,
                LiveUpdateTestConstants.AEC_SEQUENCE,
                LiveUpdateTestConstants.AEC_STRESS_S,
            )

            assert limiter_codes == {LiveUpdateTestConstants.HTTP_OK}
            assert aec_codes == {LiveUpdateTestConstants.HTTP_OK}
            assert h.engine.m_get_blocks_processed() > blocks_before
            worker = h.engine.m_worker_thread
            assert worker is not None and worker.is_alive()
            assert h.engine.m_get_dsp_error_count() == 0, h.engine.m_get_last_dsp_error()
        finally:
            feeder.stop()
            h.shutdown()

    def test_node_updates_run_on_the_worker_and_rejected_updates_roll_back(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        spy = ThreadSpy()
        spy.install(monkeypatch, GraphController, "_apply_node_update")
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.engine.m_start().m_is_ok()
            code, _ = h.request_json(
                "PUT",
                f"/api/nodes/{LiveUpdateTestConstants.LIMITER_ID}",
                {"params": {"ceiling": LiveUpdateTestConstants.VALID_CEILING_DB}},
            )
            assert code == LiveUpdateTestConstants.HTTP_OK
            _, before = h.request_json("GET", f"/api/nodes/{LiveUpdateTestConstants.LIMITER_ID}")

            code, _ = h.request_json(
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
            _, after = h.request_json("GET", f"/api/nodes/{LiveUpdateTestConstants.LIMITER_ID}")
            assert after["data"]["params"] == before["data"]["params"]
            assert after["data"]["params"]["ceiling"] == LiveUpdateTestConstants.VALID_CEILING_DB
        finally:
            h.shutdown()

        assert spy.thread_names == [AudioEngineConstants.WORKER_THREAD_NAME] * 2

    def test_global_mode_and_runtime_hydration_run_on_the_worker(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        mode_spy = ThreadSpy()
        hydrate_spy = ThreadSpy()
        mode_spy.install(monkeypatch, EngineControlController, "_apply_global_node_settings")
        hydrate_spy.install(monkeypatch, SettingsRuntimeHydrator, "m_apply_node_settings")
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert h.engine.m_start().m_is_ok()
            hydrate_spy.thread_names.clear()

            code, _ = h.request_json(
                "PUT", "/api/global", {"app_mode": LiveUpdateTestConstants.APP_MODE_ADV}
            )
            assert code == LiveUpdateTestConstants.HTTP_OK
            assert mode_spy.thread_names == [AudioEngineConstants.WORKER_THREAD_NAME]

            code, resp = h.request_json("GET", "/api/settings")
            assert code == LiveUpdateTestConstants.HTTP_OK
            doc = resp["data"][ApiResponseKeys.SETTINGS]
            code, _ = h.request_json("PUT", "/api/settings", {"settings": doc})
            assert code == LiveUpdateTestConstants.HTTP_OK
            assert hydrate_spy.thread_names == [AudioEngineConstants.WORKER_THREAD_NAME]
            assert h.engine.m_get_dsp_error_count() == 0
            assert h.graph.m_get_node(GraphConstants.OUTPUT_NODE_ID).m_is_ok()
        finally:
            h.shutdown()

    def test_state_endpoint_reports_dsp_error_counters(self, tmp_path: Path) -> None:
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, state = h.request_json("GET", "/api/state")
            assert code == LiveUpdateTestConstants.HTTP_OK
            assert state["data"][ApiResponseKeys.DSP_ERRORS] == {
                ApiResponseKeys.COUNT: 0,
                ApiResponseKeys.LAST_ERROR: "",
            }

            h.engine.m_record_dsp_error(ValueError(LiveUpdateTestConstants.BOOM))
            _, state = h.request_json("GET", "/api/state")
            assert state["data"][ApiResponseKeys.DSP_ERRORS] == {
                ApiResponseKeys.COUNT: 1,
                ApiResponseKeys.LAST_ERROR: f"ValueError: {LiveUpdateTestConstants.BOOM}",
            }
        finally:
            h.shutdown()
