"""End-to-end HTTP API contract for the Milestone 12 compressor and peak limiter (Task 12-002B).

Covers PUT /api/nodes/comp and PUT /api/nodes/limiter valid/invalid payloads, batch rejection
semantics (an invalid key never mutates or resets live state), reactionMode-as-preset behaviour
(a full-state GUI echo must not block the preset timing triple), ceiling/lookahead bounds, and
comp/limiter presence in the implemented-only --test-env graph.
"""

import time
from pathlib import Path
from typing import Any

import pytest

from src.api.controllers import ApiResponseKeys
from src.config.environment import EnvironmentJsonKeys
from src.config.schema import SettingsJsonKeys
from src.dsp_core import DspBaseConstants, NodeConfigMode, NodeIds
from src.dsp_graph import GraphJsonKeys
from src.dsp_nodes.compressor import (
    CompressorConstants,
    CompressorDetectMode,
    CompressorNode,
    CompressorParamKeys,
    CompressorTelemetryKeys,
)
from src.dsp_nodes.limiter import (
    LimiterConstants,
    LimiterParamKeys,
    LimiterReactionMode,
    LimiterTelemetryKeys,
    PeakLimiterNode,
)
from tests.test_api.test_live_node_updates_api import LiveAudioFeeder
from tests.test_api.test_m11_gate_api import M11GateApiHarness


class CompLimiterApiConstants:
    """Paths, payload keys, and expected values shared by the M12 API tests."""

    HTTP_OK: int = 200
    HTTP_BAD_REQUEST: int = 400
    DATA: str = "data"
    ORDERED_IDS: str = "ordered_ids"
    NODE_METRICS: str = "node_metrics"
    CUSTOM_METRICS: str = "custom_metrics"
    SAVE_COUNT: str = "save_count"
    GRAPH_PATH: str = "/api/graph"
    STATE_PATH: str = "/api/state"
    SETTINGS_SAVE_PATH: str = "/api/settings/save"
    TELEMETRY_PATH: str = "/api/telemetry/snapshot"
    COMP_PATH: str = f"/api/nodes/{NodeIds.COMP}"
    LIMITER_PATH: str = f"/api/nodes/{NodeIds.LIMITER}"
    V4_CHAIN: tuple = (
        NodeIds.INPUT,
        NodeIds.AEC,
        NodeIds.GATE,
        NodeIds.COMP,
        NodeIds.LIMITER,
        NodeIds.OUTPUT,
    )
    OUT_OF_RANGE_STEP: float = 1.0
    INVALID_MODE: str = "turbo"
    INVALID_DETECT_MODE: str = "InvalidMode"
    INVALID_BOOL: str = "yes"
    NAN_CEILING_BODY: str = '{"params": {"ceiling": NaN}}'
    NAN_THRESH_BODY: str = '{"params": {"thresh": NaN}}'
    COMP_ADVANCED_UPDATE: dict = {
        CompressorParamKeys.THRESH: -26.0,
        CompressorParamKeys.RATIO: 5.0,
        CompressorParamKeys.KNEE: 9.0,
        CompressorParamKeys.ATTACK: 6.0,
        CompressorParamKeys.RELEASE: 160.0,
        CompressorParamKeys.LOOKAHEAD: 2.0,
        CompressorParamKeys.MAKEUP: 5.0,
        CompressorParamKeys.DETECT_MODE: CompressorDetectMode.PEAK.value,
        CompressorParamKeys.RMS_WINDOW_MS: 20.0,
        CompressorParamKeys.SIDECHAIN_HPF_HZ: 90.0,
        CompressorParamKeys.AUTO_RELEASE: False,
    }
    COMP_ROLLBACK_THRESH_DB: float = -18.0
    COMP_LIVE_THRESH_DB: float = -30.0
    LIMITER_EXPLICIT_RELEASE_MS: float = 120.0
    SETTLE_S: float = 0.2
    TELEMETRY_KEYS: tuple = (
        CompressorTelemetryKeys.INPUT_DBFS,
        CompressorTelemetryKeys.GAIN_REDUCTION_DB,
        CompressorTelemetryKeys.MOMENTARY_LUFS,
    )
    LIMITER_TELEMETRY_KEYS: tuple = (
        LimiterTelemetryKeys.CEILING_DBFS,
        LimiterTelemetryKeys.OUTPUT_TRUE_PEAK_DBTP,
        LimiterTelemetryKeys.LATENCY_SAMPLES,
    )


class ResetSpy:
    """Counts AudioNode.reset() calls so a rejected batch can be proven non-destructive."""

    def __init__(self) -> None:
        self.calls: dict = {NodeIds.COMP: 0, NodeIds.LIMITER: 0}

    def install(self, monkeypatch: pytest.MonkeyPatch) -> bool:
        """Wrap CompressorNode.reset and PeakLimiterNode.reset with call counters."""
        owners = ((NodeIds.COMP, CompressorNode), (NodeIds.LIMITER, PeakLimiterNode))
        for node_id, owner in owners:
            monkeypatch.setattr(owner, "m_reset", self._wrapper(owner.m_reset, node_id))
        return True

    def _wrapper(self, original: Any, node_id: str) -> Any:
        """Build one counting replacement for a node's reset method."""
        spy = self

        def counting_reset(instance: Any) -> bool:
            spy.calls[node_id] += 1
            return bool(original(instance))

        return counting_reset


class NodeApiAsserts:
    """Payload comparison helpers shared by the M12 API tests."""

    @classmethod
    def comp_defaults(cls) -> dict:
        """Factory defaults the fresh --test-env boot must expose for comp."""
        return {
            CompressorParamKeys.THRESH: CompressorConstants.DEFAULT_THRESH_DB,
            CompressorParamKeys.RATIO: CompressorConstants.DEFAULT_RATIO,
            CompressorParamKeys.KNEE: CompressorConstants.DEFAULT_KNEE_DB,
            CompressorParamKeys.ATTACK: CompressorConstants.DEFAULT_ATTACK_MS,
            CompressorParamKeys.RELEASE: CompressorConstants.DEFAULT_RELEASE_MS,
            CompressorParamKeys.LOOKAHEAD: CompressorConstants.DEFAULT_LOOKAHEAD_MS,
            CompressorParamKeys.MAKEUP: CompressorConstants.DEFAULT_MAKEUP_DB,
            CompressorParamKeys.WHISPER_BOOST: CompressorConstants.DEFAULT_WHISPER_BOOST_DB,
            CompressorParamKeys.YELL_TAME: CompressorConstants.DEFAULT_YELL_TAME_PCT,
            CompressorParamKeys.TARGET_VOL: CompressorConstants.DEFAULT_TARGET_VOL_DB,
            CompressorParamKeys.DETECT_MODE: CompressorDetectMode.RMS.value,
            CompressorParamKeys.RMS_WINDOW_MS: CompressorConstants.DEFAULT_RMS_WINDOW_MS,
            CompressorParamKeys.SIDECHAIN_HPF_HZ: CompressorConstants.DEFAULT_SIDECHAIN_HPF_HZ,
            CompressorParamKeys.AUTO_RELEASE: CompressorConstants.DEFAULT_AUTO_RELEASE,
        }

    @classmethod
    def limiter_defaults(cls) -> dict:
        """Factory defaults the fresh --test-env boot must expose for limiter."""
        return {
            LimiterParamKeys.CEILING: LimiterConstants.DEFAULT_CEILING_DB,
            LimiterParamKeys.RELEASE: LimiterConstants.DEFAULT_RELEASE_MS,
            LimiterParamKeys.LOOKAHEAD: LimiterConstants.DEFAULT_LOOKAHEAD_MS,
            LimiterParamKeys.HOLD_MS: LimiterConstants.DEFAULT_HOLD_MS,
            LimiterParamKeys.REACTION_MODE: LimiterReactionMode.FAST.value,
            LimiterParamKeys.TRUE_PEAK: LimiterConstants.DEFAULT_TRUE_PEAK,
            LimiterParamKeys.AUTO_RELEASE: LimiterConstants.DEFAULT_AUTO_RELEASE,
        }

    @classmethod
    def params_match(cls, actual: dict, expected: dict) -> bool:
        """Assert two parameter dictionaries agree key-for-key (floats within repr tolerance)."""
        assert sorted(actual) == sorted(expected), (sorted(actual), sorted(expected))
        for key, want in expected.items():
            got = actual[key]
            if isinstance(want, (bool, str)):
                assert got == want, key
            else:
                assert got == pytest.approx(float(want)), key
        return True

    @classmethod
    def node_params(cls, h: M11GateApiHarness, path: str) -> dict:
        """Read back the live parameter dictionary of one node."""
        code, resp = h.request_json("GET", path)
        assert code == CompLimiterApiConstants.HTTP_OK
        return resp[CompLimiterApiConstants.DATA][SettingsJsonKeys.PARAMS]  # type: ignore[index]


class TestCompAndLimiterApi:
    """HTTP contract coverage for the Milestone 12 dynamics nodes."""

    def test_test_env_graph_contains_comp_and_limiter_with_factory_defaults(
        self, tmp_path: Path
    ) -> None:
        """The implemented-only --test-env graph chains comp and limiter and reports defaults."""
        c = CompLimiterApiConstants
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, graph = h.request_json("GET", c.GRAPH_PATH)
            assert code == c.HTTP_OK
            data = graph[c.DATA]  # type: ignore[index]
            assert data[c.ORDERED_IDS] == list(c.V4_CHAIN)

            code, state = h.request_json("GET", c.STATE_PATH)
            assert code == c.HTTP_OK
            env = state[c.DATA][ApiResponseKeys.ENVIRONMENT]  # type: ignore[index]
            assert env[EnvironmentJsonKeys.IMPLEMENTED_NODES] == list(c.V4_CHAIN)

            expectations = (
                (c.COMP_PATH, NodeApiAsserts.comp_defaults()),
                (c.LIMITER_PATH, NodeApiAsserts.limiter_defaults()),
            )
            for path, expected in expectations:
                code, resp = h.request_json("GET", path)
                assert code == c.HTTP_OK, path
                node = resp[c.DATA]  # type: ignore[index]
                assert node[GraphJsonKeys.IS_IMPLEMENTED] is True, path
                assert node[SettingsJsonKeys.MODE] == NodeConfigMode.BASIC.value, path
                assert node[SettingsJsonKeys.ENABLED] is True, path
                assert NodeApiAsserts.params_match(node[SettingsJsonKeys.PARAMS], expected)
        finally:
            h.shutdown()

    def test_comp_valid_advanced_batch_and_invalid_payload_rollback(self, tmp_path: Path) -> None:
        """PUT /api/nodes/comp accepts a full Advanced batch and rejects every out-of-range key."""
        c = CompLimiterApiConstants
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, resp = h.request_json(
                "PUT",
                c.COMP_PATH,
                {
                    ApiResponseKeys.PREVIEW: False,
                    SettingsJsonKeys.MODE: NodeConfigMode.ADVANCED.value,
                    SettingsJsonKeys.PARAMS: c.COMP_ADVANCED_UPDATE,
                },
            )
            assert code == c.HTTP_OK
            data = resp[c.DATA]  # type: ignore[index]
            assert data[SettingsJsonKeys.MODE] == NodeConfigMode.ADVANCED.value
            expected = {**NodeApiAsserts.comp_defaults(), **c.COMP_ADVANCED_UPDATE}
            assert NodeApiAsserts.params_match(data[SettingsJsonKeys.PARAMS], expected)

            step = c.OUT_OF_RANGE_STEP
            invalid_payloads: list[dict[str, object] | str] = [
                {SettingsJsonKeys.PARAMS: {CompressorParamKeys.THRESH: step}},
                {SettingsJsonKeys.PARAMS: {CompressorParamKeys.THRESH: True}},
                {SettingsJsonKeys.PARAMS: {CompressorParamKeys.RATIO: 0.5}},
                {SettingsJsonKeys.PARAMS: {CompressorParamKeys.RATIO: 21.0}},
                {
                    SettingsJsonKeys.PARAMS: {
                        CompressorParamKeys.KNEE: CompressorConstants.MAX_KNEE_DB + step
                    }
                },
                {
                    SettingsJsonKeys.PARAMS: {
                        CompressorParamKeys.ATTACK: CompressorConstants.MIN_ATTACK_MS - 0.4
                    }
                },
                {
                    SettingsJsonKeys.PARAMS: {
                        CompressorParamKeys.RELEASE: CompressorConstants.MAX_RELEASE_MS + step
                    }
                },
                {
                    SettingsJsonKeys.PARAMS: {
                        CompressorParamKeys.LOOKAHEAD: CompressorConstants.MAX_LOOKAHEAD_MS + step
                    }
                },
                {
                    SettingsJsonKeys.PARAMS: {
                        CompressorParamKeys.MAKEUP: CompressorConstants.MAX_MAKEUP_DB + step
                    }
                },
                {
                    SettingsJsonKeys.PARAMS: {
                        CompressorParamKeys.WHISPER_BOOST: (
                            CompressorConstants.MAX_WHISPER_BOOST_DB + step
                        )
                    }
                },
                {
                    SettingsJsonKeys.PARAMS: {
                        CompressorParamKeys.YELL_TAME: CompressorConstants.MAX_YELL_TAME_PCT + step
                    }
                },
                {
                    SettingsJsonKeys.PARAMS: {
                        CompressorParamKeys.TARGET_VOL: CompressorConstants.MAX_TARGET_VOL_DB + step
                    }
                },
                {
                    SettingsJsonKeys.PARAMS: {
                        CompressorParamKeys.RMS_WINDOW_MS: (
                            CompressorConstants.MIN_RMS_WINDOW_MS - step
                        )
                    }
                },
                {
                    SettingsJsonKeys.PARAMS: {
                        CompressorParamKeys.SIDECHAIN_HPF_HZ: (
                            CompressorConstants.MAX_SIDECHAIN_HPF_HZ + step
                        )
                    }
                },
                {SettingsJsonKeys.PARAMS: {CompressorParamKeys.DETECT_MODE: c.INVALID_DETECT_MODE}},
                {SettingsJsonKeys.PARAMS: {CompressorParamKeys.AUTO_RELEASE: c.INVALID_BOOL}},
                c.NAN_THRESH_BODY,
            ]
            for bad in invalid_payloads:
                code_err, _ = h.request_json("PUT", c.COMP_PATH, bad)
                assert code_err == c.HTTP_BAD_REQUEST, f"expected 400 for {bad}"

            assert NodeApiAsserts.params_match(NodeApiAsserts.node_params(h, c.COMP_PATH), expected)
        finally:
            h.shutdown()

    def test_comp_invalid_batch_leaves_valid_sibling_key_unapplied(self, tmp_path: Path) -> None:
        """One rejected key in a batch must stop the whole batch, not just itself."""
        c = CompLimiterApiConstants
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert (
                h.request_json(
                    "PUT",
                    c.COMP_PATH,
                    {SettingsJsonKeys.PARAMS: {CompressorParamKeys.THRESH: c.COMP_LIVE_THRESH_DB}},
                )[0]
                == c.HTTP_OK
            )
            code, _ = h.request_json(
                "PUT",
                c.COMP_PATH,
                {
                    SettingsJsonKeys.PARAMS: {
                        CompressorParamKeys.THRESH: c.COMP_ROLLBACK_THRESH_DB,
                        CompressorParamKeys.RATIO: CompressorConstants.MAX_RATIO + 1.0,
                    }
                },
            )
            assert code == c.HTTP_BAD_REQUEST
            params = NodeApiAsserts.node_params(h, c.COMP_PATH)
            assert params[CompressorParamKeys.THRESH] == pytest.approx(c.COMP_LIVE_THRESH_DB)
            assert params[CompressorParamKeys.RATIO] == pytest.approx(
                CompressorConstants.DEFAULT_RATIO
            )
        finally:
            h.shutdown()

    def test_limiter_ceiling_and_lookahead_bounds_are_enforced(self, tmp_path: Path) -> None:
        """Boundary ceilings/lookaheads are accepted; anything outside is rejected and ignored."""
        c = CompLimiterApiConstants
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            accepted = (
                (LimiterParamKeys.CEILING, LimiterConstants.MIN_CEILING_DB),
                (LimiterParamKeys.CEILING, LimiterConstants.MAX_CEILING_DB),
                (LimiterParamKeys.LOOKAHEAD, LimiterConstants.MIN_LOOKAHEAD_MS),
                (LimiterParamKeys.LOOKAHEAD, LimiterConstants.MAX_LOOKAHEAD_MS),
                (LimiterParamKeys.RELEASE, LimiterConstants.MIN_RELEASE_MS),
                (LimiterParamKeys.RELEASE, LimiterConstants.MAX_RELEASE_MS),
                (LimiterParamKeys.HOLD_MS, LimiterConstants.MIN_HOLD_MS),
                (LimiterParamKeys.HOLD_MS, LimiterConstants.MAX_HOLD_MS),
            )
            for key, value in accepted:
                code, resp = h.request_json(
                    "PUT", c.LIMITER_PATH, {SettingsJsonKeys.PARAMS: {key: value}}
                )
                assert code == c.HTTP_OK, (key, value)
                echoed = resp[c.DATA][SettingsJsonKeys.PARAMS]  # type: ignore[index]
                assert echoed[key] == pytest.approx(float(value)), (key, value)

            step = c.OUT_OF_RANGE_STEP
            rejected = (
                {LimiterParamKeys.CEILING: LimiterConstants.MAX_CEILING_DB + step},
                {LimiterParamKeys.CEILING: LimiterConstants.MIN_CEILING_DB - step},
                {LimiterParamKeys.CEILING: True},
                {LimiterParamKeys.LOOKAHEAD: LimiterConstants.MIN_LOOKAHEAD_MS - 0.25},
                {LimiterParamKeys.LOOKAHEAD: LimiterConstants.MAX_LOOKAHEAD_MS + step},
                {LimiterParamKeys.RELEASE: LimiterConstants.MAX_RELEASE_MS + step},
                {LimiterParamKeys.RELEASE: LimiterConstants.MIN_RELEASE_MS - step},
                {LimiterParamKeys.HOLD_MS: LimiterConstants.MIN_HOLD_MS - step},
                {LimiterParamKeys.HOLD_MS: LimiterConstants.MAX_HOLD_MS + step},
                {LimiterParamKeys.TRUE_PEAK: c.INVALID_BOOL},
                {LimiterParamKeys.AUTO_RELEASE: c.INVALID_BOOL},
            )
            for bad in rejected:
                before = NodeApiAsserts.node_params(h, c.LIMITER_PATH)
                code, _ = h.request_json("PUT", c.LIMITER_PATH, {SettingsJsonKeys.PARAMS: bad})
                assert code == c.HTTP_BAD_REQUEST, bad
                assert NodeApiAsserts.node_params(h, c.LIMITER_PATH) == before, bad

            before = NodeApiAsserts.node_params(h, c.LIMITER_PATH)
            code, _ = h.request_json("PUT", c.LIMITER_PATH, c.NAN_CEILING_BODY)
            assert code == c.HTTP_BAD_REQUEST
            assert NodeApiAsserts.node_params(h, c.LIMITER_PATH) == before
        finally:
            h.shutdown()

    def test_limiter_reaction_mode_preset_and_full_state_echo(self, tmp_path: Path) -> None:
        """reactionMode behaves as a preset: timings follow the mode, explicit keys still win."""
        c = CompLimiterApiConstants
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, resp = h.request_json(
                "PUT",
                c.LIMITER_PATH,
                {
                    SettingsJsonKeys.PARAMS: {
                        LimiterParamKeys.REACTION_MODE: LimiterReactionMode.SMOOTH.value
                    }
                },
            )
            assert code == c.HTTP_OK
            params = resp[c.DATA][SettingsJsonKeys.PARAMS]  # type: ignore[index]
            assert params[LimiterParamKeys.REACTION_MODE] == LimiterReactionMode.SMOOTH.value
            assert params[LimiterParamKeys.RELEASE] == pytest.approx(
                LimiterConstants.SMOOTH_RELEASE_MS
            )
            assert params[LimiterParamKeys.LOOKAHEAD] == pytest.approx(
                LimiterConstants.SMOOTH_LOOKAHEAD_MS
            )
            assert params[LimiterParamKeys.HOLD_MS] == pytest.approx(
                LimiterConstants.SMOOTH_HOLD_MS
            )

            # A GUI full-state echo carries the live timing triple back verbatim; it must not
            # suppress the preset, so switching to fast still lands the FAST timings.
            echo = {
                LimiterParamKeys.REACTION_MODE: LimiterReactionMode.FAST.value,
                LimiterParamKeys.RELEASE: LimiterConstants.SMOOTH_RELEASE_MS,
                LimiterParamKeys.LOOKAHEAD: LimiterConstants.SMOOTH_LOOKAHEAD_MS,
                LimiterParamKeys.HOLD_MS: LimiterConstants.SMOOTH_HOLD_MS,
                LimiterParamKeys.CEILING: LimiterConstants.DEFAULT_CEILING_DB,
                LimiterParamKeys.TRUE_PEAK: LimiterConstants.DEFAULT_TRUE_PEAK,
                LimiterParamKeys.AUTO_RELEASE: LimiterConstants.DEFAULT_AUTO_RELEASE,
            }
            code, resp = h.request_json("PUT", c.LIMITER_PATH, {SettingsJsonKeys.PARAMS: echo})
            assert code == c.HTTP_OK
            params = resp[c.DATA][SettingsJsonKeys.PARAMS]  # type: ignore[index]
            assert params[LimiterParamKeys.REACTION_MODE] == LimiterReactionMode.FAST.value
            assert params[LimiterParamKeys.RELEASE] == pytest.approx(
                LimiterConstants.FAST_RELEASE_MS
            )
            assert params[LimiterParamKeys.LOOKAHEAD] == pytest.approx(
                LimiterConstants.FAST_LOOKAHEAD_MS
            )
            assert params[LimiterParamKeys.HOLD_MS] == pytest.approx(LimiterConstants.FAST_HOLD_MS)

            # An explicit timing key that differs from the live value overrides the preset.
            code, resp = h.request_json(
                "PUT",
                c.LIMITER_PATH,
                {
                    SettingsJsonKeys.PARAMS: {
                        LimiterParamKeys.REACTION_MODE: LimiterReactionMode.SMOOTH.value,
                        LimiterParamKeys.RELEASE: c.LIMITER_EXPLICIT_RELEASE_MS,
                    }
                },
            )
            assert code == c.HTTP_OK
            params = resp[c.DATA][SettingsJsonKeys.PARAMS]  # type: ignore[index]
            assert params[LimiterParamKeys.RELEASE] == pytest.approx(c.LIMITER_EXPLICIT_RELEASE_MS)
            assert params[LimiterParamKeys.LOOKAHEAD] == pytest.approx(
                LimiterConstants.SMOOTH_LOOKAHEAD_MS
            )
            assert params[LimiterParamKeys.HOLD_MS] == pytest.approx(
                LimiterConstants.SMOOTH_HOLD_MS
            )

            before = NodeApiAsserts.node_params(h, c.LIMITER_PATH)
            code, _ = h.request_json(
                "PUT",
                c.LIMITER_PATH,
                {
                    SettingsJsonKeys.PARAMS: {
                        LimiterParamKeys.REACTION_MODE: c.INVALID_MODE,
                    }
                },
            )
            assert code == c.HTTP_BAD_REQUEST
            assert NodeApiAsserts.node_params(h, c.LIMITER_PATH) == before
        finally:
            h.shutdown()

    def test_rejected_batches_never_reset_live_state_or_persist(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """While audio runs, an invalid key rolls back, never resets the node, never persists."""
        c = CompLimiterApiConstants
        spy = ResetSpy()
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        feeder = LiveAudioFeeder(h)
        try:
            assert h.request_json("POST", c.SETTINGS_SAVE_PATH, {})[0] == c.HTTP_OK
            time.sleep(c.SETTLE_S)
            _, state0 = h.request_json("GET", c.STATE_PATH)
            status0 = state0[c.DATA][ApiResponseKeys.SETTINGS_STATUS]  # type: ignore[index]
            save_count = status0[c.SAVE_COUNT]

            assert h.engine.start().m_is_ok()
            feeder.start()
            # Installed after boot so the start-up pipeline reset is not mistaken for a rollback.
            spy.install(monkeypatch)

            rejected: tuple[tuple[str, dict[str, object]], ...] = (
                (
                    c.COMP_PATH,
                    {
                        SettingsJsonKeys.PARAMS: {
                            CompressorParamKeys.THRESH: c.COMP_ROLLBACK_THRESH_DB,
                            CompressorParamKeys.RATIO: CompressorConstants.MAX_RATIO + 1.0,
                        }
                    },
                ),
                (
                    c.LIMITER_PATH,
                    {
                        SettingsJsonKeys.PARAMS: {
                            LimiterParamKeys.CEILING: LimiterConstants.DEFAULT_CEILING_DB,
                            LimiterParamKeys.LOOKAHEAD: LimiterConstants.MAX_LOOKAHEAD_MS + 1.0,
                        }
                    },
                ),
            )
            for path, payload in rejected:
                code, _ = h.request_json("PUT", path, payload)
                assert code == c.HTTP_BAD_REQUEST, path

            assert spy.calls == {NodeIds.COMP: 0, NodeIds.LIMITER: 0}
            assert NodeApiAsserts.params_match(
                NodeApiAsserts.node_params(h, c.COMP_PATH), NodeApiAsserts.comp_defaults()
            )
            assert NodeApiAsserts.params_match(
                NodeApiAsserts.node_params(h, c.LIMITER_PATH), NodeApiAsserts.limiter_defaults()
            )
            assert h.state_store.get_sync_status().is_dirty() is False
            assert h.engine.get_dsp_error_count() == 0, h.engine.get_last_dsp_error()
            assert h.engine.get_blocks_processed() > 0

            time.sleep(c.SETTLE_S)
            code, tel = h.request_json("GET", c.TELEMETRY_PATH)
            assert code == c.HTTP_OK
            metrics = tel[c.DATA][c.NODE_METRICS]  # type: ignore[index]
            comp_metrics = metrics[NodeIds.COMP][c.CUSTOM_METRICS]  # type: ignore[index]
            limiter_metrics = metrics[NodeIds.LIMITER][c.CUSTOM_METRICS]  # type: ignore[index]
            for key in c.TELEMETRY_KEYS:
                assert key in comp_metrics, key
            for key in c.LIMITER_TELEMETRY_KEYS:
                assert key in limiter_metrics, key
            # Live meters are still reading the running stream, not the idle post-reset state.
            assert float(comp_metrics[CompressorTelemetryKeys.INPUT_DBFS]) > (
                DspBaseConstants.SILENCE_DBFS
            )

            time.sleep(c.SETTLE_S)
            _, state1 = h.request_json("GET", c.STATE_PATH)
            status1 = state1[c.DATA][ApiResponseKeys.SETTINGS_STATUS]  # type: ignore[index]
            assert status1[c.SAVE_COUNT] == save_count
        finally:
            feeder.stop()
            h.shutdown()
