"""M10 review (2026-12-19): lifecycle, bypass and preset behaviour of HighPassFilterNode.

KD-020 and KD-021 are fixed (Task 10-002).
"""

import re
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode
from src.dsp_math import HighPassSlopeCrossfader
from src.dsp_nodes.highpass import HighPassFilterNode, HpfParamKeys
from tests.support.hpf_click_meter import HpfClickMeter
from tests.support.hpf_response_probe import HpfResponseProbe
from tests.support.m10_hpf_test_constants import M10HpfTestConstants
from tests.support.m10_review_constants import M10ReviewConstants


class TestHighPassReview:
    """T-REV-01..11."""

    @staticmethod
    def c_Gain(node: HighPassFilterNode, freq: float, fs: int = M10HpfTestConstants.FS) -> float:
        """Measure the node's steady-state gain at freq."""
        try:
            return HpfResponseProbe.s_MeasuredGainDb(
                node.m_process, freq, fs, M10HpfTestConstants.BLOCK
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_LatchedNode() -> HighPassFilterNode:
        """Return a primed node whose last slope change (to 6 dB/oct) is still latched."""
        try:
            node = HighPassFilterNode(sample_rate=M10HpfTestConstants.FS)
            node.m_process(np.zeros(M10HpfTestConstants.BLOCK, dtype=np.float32))
            assert node.m_set_parameter(HpfParamKeys.SLOPE, "24 dB/oct").m_is_ok()
            assert node.m_set_parameter(HpfParamKeys.SLOPE, "6 dB/oct").m_is_ok()
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_ResolvedSource(source: Path) -> str:
        """Return a webapp source with the neutral Q constant replaced by its declared value."""
        try:
            declared = re.search(
                M10ReviewConstants.TS_NEUTRAL_Q_PATTERN,
                M10ReviewConstants.HPF_UI_TS.read_text(encoding="utf-8"),
            )
            assert declared is not None
            text = source.read_text(encoding="utf-8").replace("\r\n", "\n")
            return text.replace(M10ReviewConstants.TS_NEUTRAL_Q_NAME, declared.group(1))
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_WebappPresets(cls) -> dict[str, dict[str, Any]]:
        """Return the high-pass presets of nodePresets.ts: preset id to its settings."""
        try:
            text = cls.c_ResolvedSource(M10ReviewConstants.PRESETS_TS)
            block = re.search(M10ReviewConstants.TS_HPF_BLOCK_PATTERN, text, re.DOTALL)
            assert block is not None
            presets: dict[str, dict[str, Any]] = {}
            for name, body in re.findall(M10ReviewConstants.TS_PRESET_PATTERN, block.group(1)):
                presets[name] = {
                    key: raw.strip("'") if raw.startswith("'") else float(raw)
                    for key, raw in re.findall(M10ReviewConstants.TS_VALUE_PATTERN, body)
                }
            assert presets and len(presets) == len(block.group(1).splitlines())
            return presets
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_ReenabledPeak(resume: np.ndarray) -> float:
        """Warm the node, bypass it for BYPASS_BLOCKS, re-enable, return the peak over resume."""
        try:
            node = HighPassFilterNode(sample_rate=M10HpfTestConstants.FS)
            warm = HpfClickMeter.s_LowBandSignal(
                M10HpfTestConstants.FS,
                M10HpfTestConstants.BLOCK * M10ReviewConstants.WARM_BLOCKS,
                0,
                1,
            )
            HpfClickMeter.s_RunBlocks(node.m_process, warm, M10HpfTestConstants.BLOCK)
            assert node.m_set_enabled(False)
            idle = np.zeros(
                M10HpfTestConstants.BLOCK * M10ReviewConstants.BYPASS_BLOCKS, dtype=np.float32
            )
            HpfClickMeter.s_RunBlocks(node.m_process, idle, M10HpfTestConstants.BLOCK)
            assert node.m_set_enabled(True)
            out = HpfClickMeter.s_RunBlocks(node.m_process, resume, M10HpfTestConstants.BLOCK)
            return float(np.max(np.abs(out)))
        except Exception:
            raise
        finally:
            pass

    def test_t_rev_01_live_sample_rate_change_keeps_response(self) -> None:
        """T-REV-01: m_set_sample_rate on a running node keeps -3.01 dB at fc (no latch)."""
        try:
            node = HighPassFilterNode(sample_rate=M10HpfTestConstants.FS)
            node.m_process(np.zeros(M10HpfTestConstants.BLOCK, dtype=np.float32))
            for fs in (
                M10ReviewConstants.RATE_LOW,
                M10ReviewConstants.RATE_HIGH,
                M10HpfTestConstants.FS,
            ):
                assert node.m_set_sample_rate(fs).m_is_ok()
                gain = self.c_Gain(node, M10HpfTestConstants.DEFAULT_CUTOFF_HZ, fs)
                assert (
                    abs(gain - M10HpfTestConstants.GAIN_AT_FC_DB)
                    < M10HpfTestConstants.STEADY_TOL_DB
                ), (fs, gain)
        except Exception:
            raise
        finally:
            pass

    def test_t_rev_02_latched_slope_is_applied_when_audio_keeps_flowing(self) -> None:
        """T-REV-02: without a reset, 24 then 6 dB/oct settles at the 6 dB/oct response."""
        try:
            gain = self.c_Gain(self.c_LatchedNode(), M10HpfTestConstants.DEFAULT_CUTOFF_HZ / 2.0)
            assert abs(gain - M10HpfTestConstants.HALF_FC_DB[0]) < M10ReviewConstants.GAIN_TOL_DB
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("action", ["reset", "sample_rate"])
    def test_t_rev_03_latched_slope_survives_reset(self, action: str) -> None:
        """T-REV-03: m_reset / m_set_sample_rate must leave the filter at the stored slope."""
        try:
            node = self.c_LatchedNode()
            if action == "reset":
                assert node.m_reset()
            else:
                assert node.m_set_sample_rate(M10HpfTestConstants.FS).m_is_ok()
            gain = self.c_Gain(node, M10HpfTestConstants.DEFAULT_CUTOFF_HZ / 2.0)
            assert node.m_parameters[HpfParamKeys.SLOPE] == "6 dB/oct"
            assert abs(gain - M10HpfTestConstants.HALF_FC_DB[0]) < M10ReviewConstants.GAIN_TOL_DB, (
                gain
            )
        except Exception:
            raise
        finally:
            pass

    def test_t_rev_04_reenable_into_silence_is_silent(self) -> None:
        """T-REV-04: after bypass, silence in must give silence out."""
        try:
            silence = np.zeros(
                M10HpfTestConstants.BLOCK * M10ReviewConstants.WARM_BLOCKS, dtype=np.float32
            )
            peak = self.c_ReenabledPeak(silence)
            assert peak < M10ReviewConstants.SILENCE_PEAK, peak
        except Exception:
            raise
        finally:
            pass

    def test_t_rev_05_reenable_never_exceeds_input_peak(self) -> None:
        """T-REV-05: re-enable at any phase keeps the peak within 1.1 x the input peak."""
        try:
            worst = 0.0
            for phase in range(M10HpfTestConstants.SWITCH_PHASES):
                x = HpfClickMeter.s_LowBandSignal(
                    M10HpfTestConstants.FS,
                    M10HpfTestConstants.BLOCK * M10ReviewConstants.WARM_BLOCKS,
                    phase,
                    M10HpfTestConstants.SWITCH_PHASES,
                )
                worst = max(worst, self.c_ReenabledPeak(x) / float(np.max(np.abs(x))))
            assert worst <= M10ReviewConstants.MAX_REENABLE_RATIO, worst
        except Exception:
            raise
        finally:
            pass

    def test_t_rev_06_webapp_preset_is_butterworth_from_advanced_q2(self) -> None:
        """T-REV-06: a preset picked in Advanced mode with Q = 2 gives -3.01 dB at its cutoff.

        nodePresets.ts is the only place that holds the presets; the node takes over each value.
        """
        try:
            presets = self.c_WebappPresets()
            for preset_id, values in presets.items():
                node = HighPassFilterNode(sample_rate=M10HpfTestConstants.FS)
                node.m_set_config_mode(NodeConfigMode.ADVANCED)
                assert node.m_set_parameter(
                    HpfParamKeys.Q_FACTOR, M10HpfTestConstants.MAX_Q
                ).m_is_ok()
                assert node.m_apply_parameter_batch(values).m_is_ok(), preset_id
                assert {key: node.m_parameters[key] for key in values} == values
                gain = self.c_Gain(node, values[HpfParamKeys.CUTOFF])
                error_db = abs(gain - M10HpfTestConstants.GAIN_AT_FC_DB)
                assert error_db < M10HpfTestConstants.STEADY_TOL_DB, (preset_id, gain)
        except Exception:
            raise
        finally:
            pass

    def test_t_rev_10_whole_pipeline_presets_set_the_neutral_q(self) -> None:
        """T-REV-10: each whole-pipeline preset sets the high-pass Q next to its cutoff."""
        try:
            text = self.c_ResolvedSource(M10ReviewConstants.OVERARCHING_TS)
            lines = re.findall(M10ReviewConstants.TS_OVERARCHING_HPF_PATTERN, text)
            assert len(lines) == M10ReviewConstants.OVERARCHING_COUNT
            assert all(M10ReviewConstants.TS_OVERARCHING_Q in line for line in lines), lines
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("method", ["m_set_order_now", "m_snap_targets"])
    def test_t_rev_11_a_dsp_failure_is_reported(
        self, method: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """T-REV-11: a slope the DSP could not apply is an error and is not stored."""
        try:
            node = HighPassFilterNode(sample_rate=M10HpfTestConstants.FS)
            slope = node.m_parameters[HpfParamKeys.SLOPE]
            monkeypatch.setattr(HighPassSlopeCrossfader, method, lambda *_args: False)
            assert node.m_set_parameter(HpfParamKeys.SLOPE, "24 dB/oct").m_is_err()
            assert node.m_parameters[HpfParamKeys.SLOPE] == slope
        except Exception:
            raise
        finally:
            pass

    def test_t_rev_11_a_refused_slope_order_is_not_heard(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """T-REV-11: the old slope keeps filtering, also after the next accepted change."""
        try:
            node = HighPassFilterNode(sample_rate=M10HpfTestConstants.FS)
            cutoff = float(str(node.m_parameters[HpfParamKeys.CUTOFF]))
            before = self.c_Gain(node, cutoff / 2.0)
            freqs = np.array([cutoff / 4.0, cutoff / 2.0, cutoff, 2.0 * cutoff])
            response = node.m_get_magnitude_response_db(freqs)
            with monkeypatch.context() as patch:
                patch.setattr(HighPassSlopeCrossfader, "m_fade_to_order", lambda *_args: False)
                assert node.m_set_parameter(HpfParamKeys.SLOPE, "24 dB/oct").m_is_err()
            np.testing.assert_array_equal(node.m_get_magnitude_response_db(freqs), response)
            assert abs(self.c_Gain(node, cutoff / 2.0) - before) < M10HpfTestConstants.STEADY_TOL_DB
            assert node.m_set_parameter(HpfParamKeys.CUTOFF, cutoff).m_is_ok()
            assert abs(self.c_Gain(node, cutoff / 2.0) - before) < M10HpfTestConstants.STEADY_TOL_DB
        except Exception:
            raise
        finally:
            pass

    def test_t_rev_09_bypass_switch_is_click_free(self) -> None:
        """T-REV-09: bypass on and off under audio keep HF click energy <= -50 dBFS."""
        try:
            part = M10HpfTestConstants.BLOCK * M10ReviewConstants.WARM_BLOCKS
            for phase in range(0, M10HpfTestConstants.SWITCH_PHASES, 3):
                node = HighPassFilterNode(sample_rate=M10HpfTestConstants.FS)
                x = HpfClickMeter.s_LowBandSignal(
                    M10HpfTestConstants.FS, part * 3, phase, M10HpfTestConstants.SWITCH_PHASES
                )

                def on_block(i: int, nd: HighPassFilterNode = node) -> bool:
                    """Bypass after one part, re-enable after two."""
                    if i in (M10ReviewConstants.WARM_BLOCKS, 2 * M10ReviewConstants.WARM_BLOCKS):
                        assert nd.m_set_enabled(i != M10ReviewConstants.WARM_BLOCKS)
                    return True

                y = HpfClickMeter.s_RunBlocks(
                    node.m_process, x, M10HpfTestConstants.BLOCK, on_block
                )
                db = HpfClickMeter.s_HfClickDbfs(
                    y, M10HpfTestConstants.FS, M10HpfTestConstants.CLICK_HF_CUTOFF_HZ, part // 2
                )
                assert db <= M10HpfTestConstants.MAX_SLOPE_CLICK_DBFS, (phase, db)
        except Exception:
            raise
        finally:
            pass

    def test_t_rev_08_reported_response_matches_measured_gain(self) -> None:
        """T-REV-08: the analytical response the node reports equals what it does to audio."""
        try:
            freqs = np.array([50.0, 85.0, 200.0])
            for slope in M10HpfTestConstants.SLOPES:
                node = HighPassFilterNode(sample_rate=M10HpfTestConstants.FS)
                assert node.m_set_parameter(HpfParamKeys.SLOPE, slope).m_is_ok()
                shown = node.m_get_magnitude_response_db(freqs)
                for freq, expected in zip(freqs, shown, strict=True):
                    gain = self.c_Gain(node, float(freq))
                    assert abs(gain - float(expected)) < M10ReviewConstants.GAIN_TOL_DB, (
                        slope,
                        freq,
                        gain,
                    )
        except Exception:
            raise
        finally:
            pass
