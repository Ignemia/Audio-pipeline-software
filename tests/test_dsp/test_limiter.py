"""Unit tests for PeakLimiterNode and src/dsp_nodes/limiter/ (Task 12-002)."""

import json
import math
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.dsp_cli import NodeCliRunner
from src.dsp_math import DspUnitConverter, TruePeakOversampler
from src.dsp_nodes.limiter import (
    LimiterConstants,
    LimiterParamKeys,
    LimiterPresetCatalog,
    LimiterReactionMode,
    LimiterTelemetryKeys,
    PeakLimiterNode,
)


class TestPeakLimiterNode:
    """Zero-overshoot preset compliance, passband transparency, batch parity, and CLI tests."""

    RATE: int = 48000
    BLOCK: int = 128

    @classmethod
    def _as_float(cls, val: object) -> float:
        assert isinstance(val, (int, float)) and not isinstance(val, bool)
        return float(val)

    @classmethod
    def _run_blocks(cls, node: PeakLimiterNode, sig: np.ndarray) -> np.ndarray:
        out = np.zeros(sig.shape[0], dtype=np.float32)
        for pos in range(0, sig.shape[0], cls.BLOCK):
            cnt = min(cls.BLOCK, sig.shape[0] - pos)
            out[pos : pos + cnt] = node.m_process(sig[pos : pos + cnt].copy())
        return out

    @classmethod
    def _probe_true_peak_db(cls, sig: np.ndarray) -> float:
        probe = TruePeakOversampler()
        peaks = np.zeros(cls.BLOCK, dtype=np.float64)
        mx = 0.0
        for pos in range(0, sig.shape[0], cls.BLOCK):
            cnt = min(cls.BLOCK, sig.shape[0] - pos)
            mx = max(mx, probe.m_detect_peaks_into(sig[pos : pos + cnt], peaks[:cnt], cnt))
        return DspUnitConverter.s_LinearToDb(mx, floor_db=-120.0)

    def test_all_five_presets_zero_overshoot_on_impulse_and_isp(self) -> None:
        assert len(LimiterPresetCatalog.s_ListPresetIds()) == 5
        impulse = np.zeros(1024, dtype=np.float32)
        impulse[200] = 4.0
        idx = np.arange(4800, dtype=np.float64)
        isp = (2.0 * np.sin(2.0 * math.pi * 0.25 * idx + math.pi / 4.0)).astype(np.float32)

        for pid in LimiterPresetCatalog.s_ListPresetIds():
            preset = LimiterPresetCatalog.s_GetPreset(pid)
            assert preset is not None
            ceiling = self._as_float(preset[LimiterParamKeys.CEILING])

            node_imp = PeakLimiterNode(sample_rate=self.RATE)
            assert node_imp.m_apply_parameter_batch(preset).m_is_ok()
            out_imp = self._run_blocks(node_imp, impulse)
            assert np.isfinite(out_imp).all()
            assert self._probe_true_peak_db(out_imp) <= ceiling + 0.05

            node_isp = PeakLimiterNode(sample_rate=self.RATE)
            assert node_isp.m_apply_parameter_batch(preset).m_is_ok()
            out_isp = self._run_blocks(node_isp, isp)
            assert self._probe_true_peak_db(out_isp) <= ceiling + 0.05
            metrics = node_isp.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert metrics[LimiterTelemetryKeys.IS_LIMITING] is True

    def test_transparent_passband_below_ceiling_after_latency(self) -> None:
        node = PeakLimiterNode(sample_rate=self.RATE)
        lat = node.m_get_latency_samples()
        assert lat == 78
        t = np.arange(4096, dtype=np.float64) / float(self.RATE)
        quiet = (0.25 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
        out = self._run_blocks(node, quiet)
        np.testing.assert_allclose(out[lat:], quiet[:-lat], atol=1e-6)
        metrics = node.m_get_telemetry().m_to_dict()["custom_metrics"]
        assert metrics[LimiterTelemetryKeys.GAIN_REDUCTION_DB] == 0.0
        assert metrics[LimiterTelemetryKeys.IS_LIMITING] is False

    def test_batch_preserves_explicit_preset_timing_and_standalone_reaction_mode(self) -> None:
        node = PeakLimiterNode(sample_rate=self.RATE)
        loud_max = LimiterPresetCatalog.s_GetPreset("loud_max")
        assert loud_max is not None
        assert node.m_apply_parameter_batch(loud_max).m_is_ok()
        params = node.m_get_all_parameters()
        assert params[LimiterParamKeys.LOOKAHEAD] == 1.0
        assert params[LimiterParamKeys.RELEASE] == 40.0
        assert node.m_get_latency_samples() == 54

        # Standalone reactionMode="smooth" applies smooth timing profile
        assert node.m_set_parameter(
            LimiterParamKeys.REACTION_MODE, LimiterReactionMode.SMOOTH.value
        ).m_is_ok()
        smooth_params = node.m_get_all_parameters()
        assert smooth_params[LimiterParamKeys.LOOKAHEAD] == LimiterConstants.SMOOTH_LOOKAHEAD_MS
        assert smooth_params[LimiterParamKeys.HOLD_MS] == LimiterConstants.SMOOTH_HOLD_MS
        assert smooth_params[LimiterParamKeys.RELEASE] == LimiterConstants.SMOOTH_RELEASE_MS
        assert node.m_get_latency_samples() == 150

    @classmethod
    def _timing(cls, node: PeakLimiterNode) -> tuple[object, object, object]:
        params = node.m_get_all_parameters()
        return (
            params[LimiterParamKeys.RELEASE],
            params[LimiterParamKeys.LOOKAHEAD],
            params[LimiterParamKeys.HOLD_MS],
        )

    @classmethod
    def _smooth_timing(cls) -> tuple[float, float, float]:
        return (
            LimiterConstants.SMOOTH_RELEASE_MS,
            LimiterConstants.SMOOTH_LOOKAHEAD_MS,
            LimiterConstants.SMOOTH_HOLD_MS,
        )

    @classmethod
    def _fast_timing(cls) -> tuple[float, float, float]:
        return (
            LimiterConstants.FAST_RELEASE_MS,
            LimiterConstants.FAST_LOOKAHEAD_MS,
            LimiterConstants.FAST_HOLD_MS,
        )

    def test_mode_change_with_full_state_echo_applies_preset(self) -> None:
        node = PeakLimiterNode(sample_rate=self.RATE)
        echo = node.m_get_all_parameters()
        echo[LimiterParamKeys.REACTION_MODE] = LimiterReactionMode.SMOOTH.value
        assert node.m_apply_parameter_batch(echo).m_is_ok()
        assert node.m_get_all_parameters()[LimiterParamKeys.REACTION_MODE] == "smooth"
        assert self._timing(node) == self._smooth_timing()
        assert node.m_get_latency_samples() == 150

        back = node.m_get_all_parameters()
        back[LimiterParamKeys.REACTION_MODE] = LimiterReactionMode.FAST.value
        assert node.m_apply_parameter_batch(back).m_is_ok()
        assert self._timing(node) == self._fast_timing()
        assert node.m_get_latency_samples() == 78

    def test_mode_change_with_explicit_changed_timing_wins_over_preset(self) -> None:
        node = PeakLimiterNode(sample_rate=self.RATE)
        # Explicit keys listed before the mode key must not be clobbered by the preset.
        batch: dict[str, object] = {
            LimiterParamKeys.RELEASE: 60.0,
            LimiterParamKeys.REACTION_MODE: "smooth",
        }
        assert node.m_apply_parameter_batch(batch).m_is_ok()
        release, lookahead, hold = self._timing(node)
        assert release == 60.0
        assert lookahead == LimiterConstants.SMOOTH_LOOKAHEAD_MS
        assert hold == LimiterConstants.SMOOTH_HOLD_MS

        # One changed value makes the whole explicit timing set authoritative (hydration/clone).
        node2 = PeakLimiterNode(sample_rate=self.RATE)
        batch2: dict[str, object] = {
            LimiterParamKeys.REACTION_MODE: "smooth",
            LimiterParamKeys.RELEASE: LimiterConstants.FAST_RELEASE_MS,
            LimiterParamKeys.LOOKAHEAD: LimiterConstants.SMOOTH_LOOKAHEAD_MS,
            LimiterParamKeys.HOLD_MS: LimiterConstants.FAST_HOLD_MS,
        }
        assert node2.m_apply_parameter_batch(batch2).m_is_ok()
        assert self._timing(node2) == (
            LimiterConstants.FAST_RELEASE_MS,
            LimiterConstants.SMOOTH_LOOKAHEAD_MS,
            LimiterConstants.FAST_HOLD_MS,
        )

    def test_unchanged_mode_does_not_touch_timing(self) -> None:
        node = PeakLimiterNode(sample_rate=self.RATE)
        assert node.m_apply_parameter_batch({LimiterParamKeys.RELEASE: 55.0}).m_is_ok()
        assert node.m_apply_parameter_batch({LimiterParamKeys.REACTION_MODE: "fast"}).m_is_ok()
        assert self._timing(node)[0] == 55.0
        assert node.m_set_parameter(LimiterParamKeys.REACTION_MODE, "FAST").m_is_ok()
        assert self._timing(node)[0] == 55.0
        both: dict[str, object] = {
            LimiterParamKeys.REACTION_MODE: "fast",
            LimiterParamKeys.LOOKAHEAD: 2.5,
        }
        assert node.m_apply_parameter_batch(both).m_is_ok()
        assert self._timing(node) == (55.0, 2.5, LimiterConstants.FAST_HOLD_MS)

    def test_invalid_mode_in_batch_rejected_without_side_effects(self) -> None:
        node = PeakLimiterNode(sample_rate=self.RATE)
        before = node.m_get_all_parameters()
        latency = node.m_get_latency_samples()
        batch: dict[str, object] = {
            LimiterParamKeys.CEILING: -3.0,
            LimiterParamKeys.RELEASE: 90.0,
            LimiterParamKeys.REACTION_MODE: "turbo",
        }
        res = node.m_apply_parameter_batch(batch, enabled=False)
        assert res.m_is_err()
        assert res.m_get_message() == LimiterConstants.MSG_INVALID_REACTION_MODE
        assert node.m_get_all_parameters() == before
        assert node.m_get_latency_samples() == latency
        assert node.m_is_enabled() is True

    def test_mode_change_with_invalid_sibling_key_is_atomic(self) -> None:
        """A valid mode change must not leak its preset timing when another key is rejected."""
        node = PeakLimiterNode(sample_rate=self.RATE)
        before = node.m_get_all_parameters()
        latency = node.m_get_latency_samples()
        batch: dict[str, object] = {
            LimiterParamKeys.REACTION_MODE: "smooth",
            LimiterParamKeys.HOLD_MS: 99.0,
        }
        assert node.m_apply_parameter_batch(batch).m_is_err()
        assert node.m_get_all_parameters() == before
        assert node.m_get_latency_samples() == latency

    def test_immutability_validation_clone_and_cli_execution(self, tmp_path: Path) -> None:
        node = PeakLimiterNode(sample_rate=self.RATE)
        assert node.m_set_parameter(LimiterParamKeys.CEILING, True).m_is_err()
        assert node.m_set_parameter(LimiterParamKeys.CEILING, -20.0).m_is_err()
        assert node.m_set_parameter(LimiterParamKeys.REACTION_MODE, "turbo").m_is_err()
        assert node.m_set_parameter(LimiterParamKeys.TRUE_PEAK, "yes").m_is_err()
        assert node.m_set_parameter(LimiterParamKeys.AUTO_RELEASE, 1).m_is_err()

        dirty = np.array(
            [0.0, float("nan"), float("inf"), -float("inf"), 4.0] + [0.0] * 123,
            dtype=np.float32,
        )
        orig = dirty.copy()
        out = node.m_process(dirty)
        assert np.isfinite(out).all()
        np.testing.assert_array_equal(np.isnan(dirty), np.isnan(orig))

        clone = node.m_create_audition_clone()
        assert isinstance(clone, PeakLimiterNode)
        assert clone.m_get_all_parameters() == node.m_get_all_parameters()
        assert clone.m_clear_parameters() is True

        # Offline CLI execution via NodeCliRunner
        in_wav = tmp_path / "in.wav"
        out_wav = tmp_path / "out.wav"
        cfg_json = tmp_path / "settings.json"
        t = np.arange(self.RATE // 4, dtype=np.float64) / float(self.RATE)
        sig = (2.0 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
        wavfile.write(str(in_wav), self.RATE, sig)
        cfg_json.write_text(json.dumps({"ceiling": -1.5, "reactionMode": "fast"}), encoding="utf-8")
        rc = NodeCliRunner.s_Run(
            PeakLimiterNode,
            ["-i", str(in_wav), "-o", str(out_wav), "-p", str(cfg_json)],
            LimiterParamKeys,
        )
        assert rc == 0
        sr_out, rendered = wavfile.read(str(out_wav))
        assert sr_out == self.RATE
        assert np.isfinite(rendered).all()
        assert self._probe_true_peak_db(rendered.astype(np.float32)) <= -1.5 + 0.05

    def test_live_reaction_mode_change_holds_the_ceiling(self) -> None:
        """KD-005: a mid-stream mode preset must duck, rebuild, and restore without overshoot."""
        tone_dbfs = 9.5
        ceiling_db = LimiterConstants.DEFAULT_CEILING_DB
        tolerance_db = 0.02
        seconds = 0.6
        change_at = 9600
        count = int(self.RATE * seconds)
        t = np.arange(count, dtype=np.float64) / float(self.RATE)
        amp = DspUnitConverter.s_DbToLinear(tone_dbfs)
        for freq_hz in (180.0, 3000.0, 11000.0):
            node = PeakLimiterNode(sample_rate=self.RATE)
            sig = (amp * np.sin(2.0 * math.pi * freq_hz * t)).astype(np.float32)
            out = np.zeros(count, dtype=np.float32)
            applied = False
            for pos in range(0, count, self.BLOCK):
                cnt = min(self.BLOCK, count - pos)
                if not applied and pos >= change_at:
                    # The GUI PUTs the whole node state, so the mode flip arrives as an echo.
                    echo = node.m_get_all_parameters()
                    echo[LimiterParamKeys.REACTION_MODE] = LimiterReactionMode.SMOOTH.value
                    assert node.m_apply_parameter_batch(echo).m_is_ok()
                    applied = True
                out[pos : pos + cnt] = node.m_process(sig[pos : pos + cnt].copy())
            assert applied is True
            assert np.isfinite(out).all()
            assert self._probe_true_peak_db(out) <= ceiling_db + tolerance_db
            assert self._timing(node) == self._smooth_timing()
            assert node.m_get_latency_samples() == 150

    def test_live_lookahead_change_holds_the_ceiling(self) -> None:
        """KD-005: a standalone live lookahead edit must not let the delay line through."""
        tone_dbfs = 9.5
        ceiling_db = LimiterConstants.DEFAULT_CEILING_DB
        tolerance_db = 0.02
        count = int(self.RATE * 0.6)
        t = np.arange(count, dtype=np.float64) / float(self.RATE)
        amp = DspUnitConverter.s_DbToLinear(tone_dbfs)
        sig = (amp * np.sin(2.0 * math.pi * 3000.0 * t)).astype(np.float32)
        for lookahead_ms in (0.5, 3.0, 5.0):
            node = PeakLimiterNode(sample_rate=self.RATE)
            out = np.zeros(count, dtype=np.float32)
            applied = False
            for pos in range(0, count, self.BLOCK):
                cnt = min(self.BLOCK, count - pos)
                if not applied and pos >= 9600:
                    assert node.m_set_parameter(LimiterParamKeys.LOOKAHEAD, lookahead_ms).m_is_ok()
                    applied = True
                out[pos : pos + cnt] = node.m_process(sig[pos : pos + cnt].copy())
            assert applied is True
            assert self._probe_true_peak_db(out) <= ceiling_db + tolerance_db
            assert self._as_float(node.m_get_all_parameters()[LimiterParamKeys.LOOKAHEAD]) == (
                lookahead_ms
            )
