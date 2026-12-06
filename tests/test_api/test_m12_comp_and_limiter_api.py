"""End-to-end HTTP API contract for Milestone 12 compressor defaults & batch atomicity."""

from pathlib import Path

import pytest

from src.api import ApiResponseKeys
from src.config import EnvironmentJsonKeys, SettingsJsonKeys
from src.dsp_core import NodeConfigMode, NodeIds
from src.dsp_graph import GraphJsonKeys
from src.dsp_nodes.compressor import CompressorConstants, CompressorParamKeys
from tests.support.comp_limiter_api_constants import CompLimiterApiConstants
from tests.support.m11_gate_api_harness import M11GateApiHarness
from tests.support.node_api_asserts import NodeApiAsserts


class TestCompAndLimiterApi:
    """HTTP contract coverage for the Milestone 12 compressor node and boot defaults."""

    def test_test_env_graph_contains_comp_and_limiter_with_factory_defaults(
        self, tmp_path: Path
    ) -> None:
        """The implemented-only --test-env graph chains comp and limiter with defaults."""
        c = CompLimiterApiConstants
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, graph = h.m_request_json("GET", c.GRAPH_PATH)
            assert code == c.HTTP_OK
            data = graph[c.DATA]
            assert data[c.ORDERED_IDS] == list(c.V4_CHAIN)

            code, state = h.m_request_json("GET", c.STATE_PATH)
            assert code == c.HTTP_OK
            env = state[c.DATA][ApiResponseKeys.ENVIRONMENT]
            assert env[EnvironmentJsonKeys.IMPLEMENTED_NODES] == [*c.V4_CHAIN, NodeIds.SPEECH_GATE]

            expectations = (
                (c.COMP_PATH, NodeApiAsserts.c_CompDefaults()),
                (c.LIMITER_PATH, NodeApiAsserts.c_LimiterDefaults()),
            )
            for path, expected in expectations:
                code, resp = h.m_request_json("GET", path)
                assert code == c.HTTP_OK, path
                node = resp[c.DATA]
                assert node[GraphJsonKeys.IS_IMPLEMENTED] is True, path
                assert node[SettingsJsonKeys.MODE] == NodeConfigMode.BASIC.value, path
                assert node[SettingsJsonKeys.ENABLED] is True, path
                assert NodeApiAsserts.c_ParamsMatch(node[SettingsJsonKeys.PARAMS], expected)
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_comp_valid_advanced_batch_and_invalid_payload_rollback(
        self, tmp_path: Path
    ) -> None:
        """PUT /api/nodes/comp accepts Advanced batch and rejects every out-of-range key."""
        c = CompLimiterApiConstants
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, resp = h.m_request_json(
                "PUT",
                c.COMP_PATH,
                {
                    ApiResponseKeys.PREVIEW: False,
                    SettingsJsonKeys.MODE: NodeConfigMode.ADVANCED.value,
                    SettingsJsonKeys.PARAMS: c.COMP_ADVANCED_UPDATE,
                },
            )
            assert code == c.HTTP_OK
            data = resp[c.DATA]
            assert data[SettingsJsonKeys.MODE] == NodeConfigMode.ADVANCED.value
            expected = {**NodeApiAsserts.c_CompDefaults(), **c.COMP_ADVANCED_UPDATE}
            assert NodeApiAsserts.c_ParamsMatch(data[SettingsJsonKeys.PARAMS], expected)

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
                        CompressorParamKeys.LOOKAHEAD: (
                            CompressorConstants.MAX_LOOKAHEAD_MS + step
                        )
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
                        CompressorParamKeys.YELL_TAME: (
                            CompressorConstants.MAX_YELL_TAME_PCT + step
                        )
                    }
                },
                {
                    SettingsJsonKeys.PARAMS: {
                        CompressorParamKeys.TARGET_VOL: (
                            CompressorConstants.MAX_TARGET_VOL_DB + step
                        )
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
                {
                    SettingsJsonKeys.PARAMS: {
                        CompressorParamKeys.DETECT_MODE: c.INVALID_DETECT_MODE
                    }
                },
                {SettingsJsonKeys.PARAMS: {CompressorParamKeys.AUTO_RELEASE: c.INVALID_BOOL}},
                c.NAN_THRESH_BODY,
            ]
            for bad in invalid_payloads:
                code_err, _ = h.m_request_json("PUT", c.COMP_PATH, bad)
                assert code_err == c.HTTP_BAD_REQUEST, f"expected 400 for {bad}"

            assert NodeApiAsserts.c_ParamsMatch(
                NodeApiAsserts.c_NodeParams(h, c.COMP_PATH), expected
            )
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_comp_invalid_batch_leaves_valid_sibling_key_unapplied(
        self, tmp_path: Path
    ) -> None:
        """One rejected key in a batch stops the whole batch atomically."""
        c = CompLimiterApiConstants
        h = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert (
                h.m_request_json(
                    "PUT",
                    c.COMP_PATH,
                    {SettingsJsonKeys.PARAMS: {CompressorParamKeys.THRESH: c.COMP_LIVE_THRESH_DB}},
                )[0]
                == c.HTTP_OK
            )
            code, _ = h.m_request_json(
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
            params = NodeApiAsserts.c_NodeParams(h, c.COMP_PATH)
            assert params[CompressorParamKeys.THRESH] == pytest.approx(c.COMP_LIVE_THRESH_DB)
            assert params[CompressorParamKeys.RATIO] == pytest.approx(
                CompressorConstants.DEFAULT_RATIO
            )
        except Exception:
            raise
        finally:
            h.m_shutdown()
