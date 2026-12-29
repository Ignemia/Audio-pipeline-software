"""HTTP API contract for PeakLimiter bounds, reactionMode presets, and no-reset rollback."""

from http import HTTPStatus
from pathlib import Path

import pytest

from src.api import ApiResponseKeys
from src.config import SettingsJsonKeys
from src.dsp_core import DspBaseConstants, NodeIds
from src.dsp_nodes.compressor import (
    CompressorConstants,
    CompressorParamKeys,
    CompressorTelemetryKeys,
)
from src.dsp_nodes.limiter import LimiterConstants, LimiterParamKeys, LimiterReactionMode
from tests.support.comp_limiter_api_constants import CompLimiterApiConstants
from tests.support.live_audio_feeder import LiveAudioFeeder
from tests.support.m11_gate_api_harness import M11GateApiHarness
from tests.support.node_api_asserts import NodeApiAsserts
from tests.support.reset_spy import ResetSpy


class TestLimiterContractApi:
    """Limiter boundary enforcement, reactionMode preset behavior, and non-destructive rollback."""

    def test_limiter_ceiling_and_lookahead_bounds_are_enforced(self, tmp_path: Path) -> None:
        """Boundary ceilings/lookaheads pass; out-of-range inputs reject without mutation."""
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
                code, resp = h.m_request_json(
                    "PUT", c.LIMITER_PATH, {SettingsJsonKeys.PARAMS: {key: value}}
                )
                assert code == HTTPStatus.OK, (key, value)
                echoed = resp[c.DATA][SettingsJsonKeys.PARAMS]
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
                before = NodeApiAsserts.c_NodeParams(h, c.LIMITER_PATH)
                code, _ = h.m_request_json("PUT", c.LIMITER_PATH, {SettingsJsonKeys.PARAMS: bad})
                assert code == HTTPStatus.BAD_REQUEST, bad
                assert NodeApiAsserts.c_NodeParams(h, c.LIMITER_PATH) == before, bad

            before = NodeApiAsserts.c_NodeParams(h, c.LIMITER_PATH)
            code, _ = h.m_request_json("PUT", c.LIMITER_PATH, c.NAN_CEILING_BODY)
            assert code == HTTPStatus.BAD_REQUEST
            assert NodeApiAsserts.c_NodeParams(h, c.LIMITER_PATH) == before
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_limiter_reaction_mode_preset_and_full_state_echo(self, tmp_path: Path) -> None:
        """reactionMode acts as a preset while explicit timing keys still override."""
        c = CompLimiterApiConstants
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, resp = h.m_request_json(
                "PUT",
                c.LIMITER_PATH,
                {
                    SettingsJsonKeys.PARAMS: {
                        LimiterParamKeys.REACTION_MODE: LimiterReactionMode.SMOOTH.value
                    }
                },
            )
            assert code == HTTPStatus.OK
            params = resp[c.DATA][SettingsJsonKeys.PARAMS]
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

            echo = {
                LimiterParamKeys.REACTION_MODE: LimiterReactionMode.FAST.value,
                LimiterParamKeys.RELEASE: LimiterConstants.SMOOTH_RELEASE_MS,
                LimiterParamKeys.LOOKAHEAD: LimiterConstants.SMOOTH_LOOKAHEAD_MS,
                LimiterParamKeys.HOLD_MS: LimiterConstants.SMOOTH_HOLD_MS,
                LimiterParamKeys.CEILING: LimiterConstants.DEFAULT_CEILING_DB,
                LimiterParamKeys.TRUE_PEAK: LimiterConstants.DEFAULT_TRUE_PEAK,
                LimiterParamKeys.AUTO_RELEASE: LimiterConstants.DEFAULT_AUTO_RELEASE,
            }
            code, resp = h.m_request_json("PUT", c.LIMITER_PATH, {SettingsJsonKeys.PARAMS: echo})
            assert code == HTTPStatus.OK
            params = resp[c.DATA][SettingsJsonKeys.PARAMS]
            assert params[LimiterParamKeys.REACTION_MODE] == LimiterReactionMode.FAST.value
            assert params[LimiterParamKeys.RELEASE] == pytest.approx(
                LimiterConstants.FAST_RELEASE_MS
            )
            assert params[LimiterParamKeys.LOOKAHEAD] == pytest.approx(
                LimiterConstants.FAST_LOOKAHEAD_MS
            )
            assert params[LimiterParamKeys.HOLD_MS] == pytest.approx(LimiterConstants.FAST_HOLD_MS)

            code, resp = h.m_request_json(
                "PUT",
                c.LIMITER_PATH,
                {
                    SettingsJsonKeys.PARAMS: {
                        LimiterParamKeys.REACTION_MODE: LimiterReactionMode.SMOOTH.value,
                        LimiterParamKeys.RELEASE: c.LIMITER_EXPLICIT_RELEASE_MS,
                    }
                },
            )
            assert code == HTTPStatus.OK
            params = resp[c.DATA][SettingsJsonKeys.PARAMS]
            assert params[LimiterParamKeys.RELEASE] == pytest.approx(c.LIMITER_EXPLICIT_RELEASE_MS)
            assert params[LimiterParamKeys.LOOKAHEAD] == pytest.approx(
                LimiterConstants.SMOOTH_LOOKAHEAD_MS
            )
            assert params[LimiterParamKeys.HOLD_MS] == pytest.approx(
                LimiterConstants.SMOOTH_HOLD_MS
            )

            before = NodeApiAsserts.c_NodeParams(h, c.LIMITER_PATH)
            code, _ = h.m_request_json(
                "PUT",
                c.LIMITER_PATH,
                {
                    SettingsJsonKeys.PARAMS: {
                        LimiterParamKeys.REACTION_MODE: c.INVALID_MODE,
                    }
                },
            )
            assert code == HTTPStatus.BAD_REQUEST
            assert NodeApiAsserts.c_NodeParams(h, c.LIMITER_PATH) == before
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_rejected_batches_never_reset_live_state_or_persist(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """While audio runs, an invalid key rolls back cleanly with zero resets/writes."""
        c = CompLimiterApiConstants
        spy = ResetSpy()
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        feeder = LiveAudioFeeder(h)
        try:
            # speech_gate (default chain, ahead of comp) would mute the test tone as non-speech.
            observe: dict[str, object] = {SettingsJsonKeys.PARAMS: {"gateMode": "observe"}}
            assert h.m_request_json("PUT", "/api/nodes/speech_gate", observe)[0] == HTTPStatus.OK
            assert h.m_request_json("POST", c.SETTINGS_SAVE_PATH, {})[0] == HTTPStatus.OK
            assert h.m_state_store.m_get_sync_status().m_is_dirty() is False  # nothing pending
            _, state0 = h.m_request_json("GET", c.STATE_PATH)
            status0 = state0[c.DATA][ApiResponseKeys.SETTINGS_STATUS]
            save_count = status0[c.SAVE_COUNT]

            assert h.m_engine.m_start().m_is_ok()
            feeder.m_start()
            spy.m_install(monkeypatch)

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
                code, _ = h.m_request_json("PUT", path, payload)
                assert code == HTTPStatus.BAD_REQUEST, path

            assert spy.m_calls == {NodeIds.COMP: 0, NodeIds.LIMITER: 0}
            assert NodeApiAsserts.c_ParamsMatch(
                NodeApiAsserts.c_NodeParams(h, c.COMP_PATH), NodeApiAsserts.c_CompDefaults()
            )
            assert NodeApiAsserts.c_ParamsMatch(
                NodeApiAsserts.c_NodeParams(h, c.LIMITER_PATH), NodeApiAsserts.c_LimiterDefaults()
            )
            assert h.m_state_store.m_get_sync_status().m_is_dirty() is False
            assert h.m_engine.m_get_dsp_error_count() == 0, h.m_engine.m_get_last_dsp_error()
            assert h.m_engine.m_get_blocks_processed() > 0

            feeder.m_wait_until_processed()
            code, tel = h.m_request_json("GET", c.TELEMETRY_PATH)
            assert code == HTTPStatus.OK
            metrics = tel[c.DATA][c.NODE_METRICS]
            comp_metrics = metrics[NodeIds.COMP][c.CUSTOM_METRICS]
            limiter_metrics = metrics[NodeIds.LIMITER][c.CUSTOM_METRICS]
            for key in c.TELEMETRY_KEYS:
                assert key in comp_metrics, key
            for key in c.LIMITER_TELEMETRY_KEYS:
                assert key in limiter_metrics, key
            assert float(comp_metrics[CompressorTelemetryKeys.INPUT_DBFS]) > (
                DspBaseConstants.SILENCE_DBFS
            )

            _, state1 = h.m_request_json("GET", c.STATE_PATH)
            status1 = state1[c.DATA][ApiResponseKeys.SETTINGS_STATUS]
            assert status1[c.SAVE_COUNT] == save_count
        except Exception:
            raise
        finally:
            feeder.m_stop()
            h.m_shutdown()
