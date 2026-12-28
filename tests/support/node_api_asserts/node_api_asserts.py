"""Payload comparison helpers shared by M12 dynamics API tests."""

from http import HTTPStatus

import pytest

from src.config import SettingsJsonKeys
from src.dsp_nodes.compressor import CompressorConstants, CompressorDetectMode, CompressorParamKeys
from src.dsp_nodes.limiter import LimiterConstants, LimiterParamKeys, LimiterReactionMode
from tests.support.comp_limiter_api_constants import CompLimiterApiConstants
from tests.support.m11_gate_api_harness import M11GateApiHarness


class NodeApiAsserts:
    """Payload comparison helpers shared by the M12 API tests."""

    @classmethod
    def c_CompDefaults(cls) -> dict[str, object]:
        """Factory defaults the fresh --test-env boot must expose for comp."""
        try:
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
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_LimiterDefaults(cls) -> dict[str, object]:
        """Factory defaults the fresh --test-env boot must expose for limiter."""
        try:
            return {
                LimiterParamKeys.CEILING: LimiterConstants.DEFAULT_CEILING_DB,
                LimiterParamKeys.RELEASE: LimiterConstants.DEFAULT_RELEASE_MS,
                LimiterParamKeys.LOOKAHEAD: LimiterConstants.DEFAULT_LOOKAHEAD_MS,
                LimiterParamKeys.HOLD_MS: LimiterConstants.DEFAULT_HOLD_MS,
                LimiterParamKeys.REACTION_MODE: LimiterReactionMode.FAST.value,
                LimiterParamKeys.TRUE_PEAK: LimiterConstants.DEFAULT_TRUE_PEAK,
                LimiterParamKeys.AUTO_RELEASE: LimiterConstants.DEFAULT_AUTO_RELEASE,
            }
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_ParamsMatch(cls, actual: dict[str, object], expected: dict[str, object]) -> bool:
        """Assert two parameter dictionaries agree key-for-key."""
        try:
            assert sorted(actual) == sorted(expected), (sorted(actual), sorted(expected))
            for key, want in expected.items():
                got = actual[key]
                if isinstance(want, (bool, str)):
                    assert got == want, key
                elif isinstance(want, (int, float)):
                    assert got == pytest.approx(float(want)), key
                else:
                    assert got == want, key
            return True
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_NodeParams(cls, h: M11GateApiHarness, path: str) -> dict[str, object]:
        """Read back the live parameter dictionary of one node."""
        try:
            code, resp = h.m_request_json("GET", path)
            assert code == HTTPStatus.OK
            data = resp[CompLimiterApiConstants.DATA]
            assert isinstance(data, dict)
            params = data[SettingsJsonKeys.PARAMS]
            assert isinstance(params, dict)
            return params
        except Exception:
            raise
        finally:
            pass
