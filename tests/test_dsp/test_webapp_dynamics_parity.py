"""The webapp's copies of the dynamics, gate, high-pass and echo values equal Python."""

import json
from pathlib import Path
from typing import Any

import pytest

from src.dsp_core import NodeConfigMode
from src.dsp_math import SoftKneeCurve
from src.dsp_nodes.aec import AecParamKeys
from src.dsp_nodes.aec.aec_parameter_config import AecParameterConfig
from src.dsp_nodes.compressor import (
    CompressorConstants,
    CompressorDetectMode,
    CompressorMacroMapper,
    CompressorPresetCatalog,
)
from src.dsp_nodes.gate.enums import GateDetectMode, GateState
from src.dsp_nodes.highpass.enums import HpfSlopeOrder
from src.dsp_nodes.limiter import LimiterConstants, LimiterPresetCatalog, LimiterReactionMode
from src.dsp_nodes.speech_gate import SpeechGatePresetCatalog
from tests.support.webapp_module_runner import WebappModuleRunner

NODE_MODULES = Path(__file__).resolve().parents[2] / "frontend" / "node_modules"
MIRRORED_PREFIXES = ("MIN_", "MAX_", "DEFAULT_", "BASIC_", "FAST_", "SMOOTH_", "NOMINAL_")
ROUNDING_STEP = 0.05 + 1e-9  # the page shows one decimal
# whisper boost dB, yell tame %, target volume dB, knee dB, release ms
MACRO_SAMPLES = (
    (0.0, 0.0, 0.0, 6.0, 100.0),
    (4.5, 45.0, 0.0, 6.0, 100.0),
    (9.0, 70.0, -6.0, 0.0, 250.0),
    (12.0, 100.0, 12.0, 20.0, 1000.0),
    (20.0, 140.0, 3.0, 8.0, 10.0),
)
# threshold dB, ratio, knee dB: below, inside and above the knee, and without one
GAIN_SAMPLES = (
    (-20.0, 1.0, 6.0),
    (-6.0, 4.0, 6.0),
    (-18.0, 4.0, 12.0),
    (-40.0, 3.5, 6.0),
    (-30.0, 8.0, 0.0),
    (-10.0, 8.0, 0.0),
)
YELL_TAME_STEPS = (0.0, 25.0, 45.0, 70.0, 100.0)
ECHO_STRENGTHS = (0.0, 25.0, 50.0, 75.0, 100.0)


class TestWebappDynamicsParity:
    """Ranges, presets and formulas that the page holds a second time."""

    @staticmethod
    def c_PageValues() -> dict[str, Any]:
        """Constants, presets and formula results as the webapp computes them."""
        try:
            samples = {
                "macros": MACRO_SAMPLES,
                "gains": GAIN_SAMPLES,
                "ratios": [
                    CompressorMacroMapper.s_ResolveBasic(0.0, step, 0.0).m_ratio
                    for step in YELL_TAME_STEPS
                ],
            }
            return WebappModuleRunner.s_Evaluate(
                """
                const ui = {
                  ...await import('./src/constants/compressorUiConstants.ts'),
                  ...await import('./src/constants/limiterUiConstants.ts'),
                  ...await import('./src/constants/gateUiConstants.ts'),
                  ...await import('./src/constants/hpfUiConstants.ts'),
                };
                const { CompressorMacroUiMapper: mapper } = await import(
                  './src/workstation/compressorMacroUiMapper.ts'
                );
                const { reactionTiming } = await import('./src/workstation/limiterReaction.ts');
                const { NODE_PRESETS } = await import('./src/constants/nodePresets.ts');
                const { GATE_STATE_LOOKS } = await import('./src/constants/gateStates.ts');
                const samples = __SAMPLES__;
                const statics = (type) => Object.fromEntries(Object.entries(type));
                const values = (presets) => Object.fromEntries(
                  Object.entries(presets).map(([id, preset]) => [id, preset.values]),
                );
                process.stdout.write(JSON.stringify({
                  compressor: { ...statics(ui.CompressorUiConstants), ...statics(mapper) },
                  limiter: statics(ui.LimiterUiConstants),
                  gate: statics(ui.GateUiConstants),
                  highPass: statics(ui.HpfUiConstants),
                  gateStates: Object.keys(GATE_STATE_LOOKS),
                  compressorPresets: values(NODE_PRESETS.comp),
                  limiterPresets: values(NODE_PRESETS.limiter),
                  speechGatePresets: values(NODE_PRESETS.speech_gate),
                  macros: samples.macros.map((sample) => mapper.resolveBasic(...sample)),
                  gains: samples.gains.map((sample) => mapper.nominalGrDb(...sample)),
                  yellTames: samples.ratios.map((ratio) => mapper.yellTameFromRatio(ratio)),
                  reactions: Object.fromEntries(['fast', 'smooth'].map(
                    (mode) => [mode, reactionTiming(mode)],
                  )),
                }));
                """.replace("__SAMPLES__", json.dumps(samples))
            )
        except Exception:
            raise
        finally:
            pass

    def test_ranges_defaults_and_coefficients(self) -> None:
        """Every mirrored compressor and limiter number has the backend's value."""
        try:
            page = self.c_PageValues()
            for copy, source in (
                (page["compressor"], CompressorConstants),
                (page["limiter"], LimiterConstants),
            ):
                names = [name for name in copy if name.startswith(MIRRORED_PREFIXES)]
                assert names
                for name in names:
                    assert copy[name] == getattr(source, name), name
            assert page["compressor"]["DETECT_MODE_RMS"] == CompressorDetectMode.RMS.value
            assert page["compressor"]["DETECT_MODE_PEAK"] == CompressorDetectMode.PEAK.value
            assert page["limiter"]["REACTION_FAST"] == LimiterReactionMode.FAST.value
            assert page["limiter"]["REACTION_SMOOTH"] == LimiterReactionMode.SMOOTH.value
        except Exception:
            raise
        finally:
            pass

    def test_gate_and_high_pass_choices(self) -> None:
        """The page knows exactly the gate states, detector modes and slopes of the backend."""
        try:
            page = self.c_PageValues()
            for copy, prefix, source in (
                (page["gate"], "DETECT_MODE_", GateDetectMode),
                (page["highPass"], "SLOPE_", HpfSlopeOrder),
            ):
                shown = [value for name, value in copy.items() if name.startswith(prefix)]
                assert shown == [member.value for member in source], prefix
            assert sorted(page["gateStates"]) == sorted(state.value for state in GateState)
        except Exception:
            raise
        finally:
            pass

    def test_presets(self) -> None:
        """The preset lists of the three panels hold the catalog values, in catalog order."""
        try:
            page = self.c_PageValues()
            assert page["compressorPresets"] == CompressorPresetCatalog.PRESETS
            assert list(page["compressorPresets"]) == list(CompressorPresetCatalog.PRESETS)
            assert page["limiterPresets"] == LimiterPresetCatalog.PRESETS
            assert list(page["limiterPresets"]) == list(LimiterPresetCatalog.PRESETS)
            gate = page["speechGatePresets"]
            assert list(gate) == list(SpeechGatePresetCatalog.PRESETS)
            for preset_id, values in gate.items():
                assert values.pop("preset") == preset_id
                assert values == SpeechGatePresetCatalog.PRESETS[preset_id], preset_id
        except Exception:
            raise
        finally:
            pass

    def test_formulas_give_the_backend_results(self) -> None:
        """Basic compressor macros, nominal gain reduction and limiter reaction timing."""
        try:
            page = self.c_PageValues()
            for sample, shown in zip(MACRO_SAMPLES, page["macros"], strict=True):
                profile = CompressorMacroMapper.s_ResolveBasic(*sample)
                for key, value in (
                    ("thresh", profile.m_thresh_db),
                    ("ratio", profile.m_ratio),
                    ("attack", profile.m_attack_ms),
                    ("makeup", profile.m_makeup_db),
                ):
                    assert abs(shown[key] - value) <= ROUNDING_STEP, (sample, key)
                assert shown["whisperBoost"] == profile.m_upward_max_db, sample
            for sample, shown_db in zip(GAIN_SAMPLES, page["gains"], strict=True):
                expected = SoftKneeCurve.s_ReductionDb(
                    *sample, CompressorConstants.NOMINAL_SPEECH_REF_DBFS
                )
                assert shown_db == pytest.approx(expected), sample
            assert page["yellTames"] == list(YELL_TAME_STEPS)
            for mode, prefix in (("fast", "FAST"), ("smooth", "SMOOTH")):
                assert page["reactions"][mode] == {
                    "release": getattr(LimiterConstants, f"{prefix}_RELEASE_MS"),
                    "lookahead": getattr(LimiterConstants, f"{prefix}_LOOKAHEAD_MS"),
                    "holdMs": getattr(LimiterConstants, f"{prefix}_HOLD_MS"),
                }
        except Exception:
            raise
        finally:
            pass

    def test_echo_strength_rule(self) -> None:
        """The page derives the same echo values from a Basic strength as the node."""
        try:
            if not NODE_MODULES.is_dir():
                pytest.skip("needs the installed webapp packages (npm ci)")
            page = WebappModuleRunner.s_Evaluate(
                """
                const { applyAecBasicMacros } = await import('./src/workstation/aecDialog.ts');
                process.stdout.write(JSON.stringify(__STRENGTHS__.map((aecStrength) => {
                  const state = { ...__DEFAULTS__, aecStrength };
                  applyAecBasicMacros(state);
                  return state;
                })));
                """.replace("__STRENGTHS__", json.dumps(ECHO_STRENGTHS)).replace(
                    "__DEFAULTS__", json.dumps(AecParameterConfig().m_snapshot_params())
                ),
                preload="./tests/appHarness.ts",
            )
            for strength, shown in zip(ECHO_STRENGTHS, page, strict=True):
                config = AecParameterConfig()
                key = AecParamKeys.AEC_STRENGTH
                config.m_store(key, float(strength), NodeConfigMode.BASIC)
                expected = config.m_snapshot_params()
                for key in (
                    AecParamKeys.STEP_SIZE,
                    AecParamKeys.RES_DEPTH_DB,
                    AecParamKeys.DTD_SENSITIVITY,
                ):
                    assert shown[key] == expected[key], (strength, key)
        except Exception:
            raise
        finally:
            pass
