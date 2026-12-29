"""Unit tests for PeakLimiterNode and src/dsp_nodes/limiter/ (Task 12-002)."""

import json
import math
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.dsp_cli import NodeCliRunner
from src.dsp_core import NodeIds, NodeRegistry
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from src.dsp_nodes.limiter import (
    LimiterConstants,
    LimiterParamKeys,
    LimiterReactionMode,
    LimiterTelemetryKeys,
    PeakLimiterNode,
)
from tests.support.true_peak_probe import TruePeakProbe
from tests.support.webapp_presets import WebappPresets


class TestPeakLimiterNode:
    """Zero-overshoot preset compliance, passband transparency, batch parity, and CLI tests."""

    RATE: int = 48000
    BLOCK: int = 128
    LOUD_DBFS: float = 9.5
    LOUD_SECONDS: float = 0.6
    CHANGE_AT: int = 9600
    # A limited loud tone is this close to a limiter with the same settings, and to the ceiling.
    LEVEL_TOLERANCE_DB: float = 0.1
    PEAK_SHORTFALL_DB: float = 0.3

    @classmethod
    def c_AsFloat(cls, val: object) -> float:
        """Convert object parameter value to float with runtime check."""
        try:
            assert isinstance(val, (int, float)) and not isinstance(val, bool)
            return float(val)
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_RunBlocks(cls, node: PeakLimiterNode, sig: np.ndarray) -> np.ndarray:
        """Process signal through limiter block-by-block."""
        try:
            out = np.zeros(sig.shape[0], dtype=np.float32)
            for pos in range(0, sig.shape[0], cls.BLOCK):
                cnt = min(cls.BLOCK, sig.shape[0] - pos)
                out[pos : pos + cnt] = node.m_process(sig[pos : pos + cnt].copy())
            return out
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Timing(cls, node: PeakLimiterNode) -> tuple[object, object, object]:
        """Return (release, lookahead, holdMs) parameter triple."""
        try:
            params = node.m_get_all_parameters()
            return (
                params[LimiterParamKeys.RELEASE],
                params[LimiterParamKeys.LOOKAHEAD],
                params[LimiterParamKeys.HOLD_MS],
            )
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_SmoothTiming(cls) -> tuple[float, float, float]:
        """Return canonical SMOOTH timing triple."""
        try:
            return (
                LimiterConstants.SMOOTH_RELEASE_MS,
                LimiterConstants.SMOOTH_LOOKAHEAD_MS,
                LimiterConstants.SMOOTH_HOLD_MS,
            )
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_FastTiming(cls) -> tuple[float, float, float]:
        """Return canonical FAST timing triple."""
        try:
            return (
                LimiterConstants.FAST_RELEASE_MS,
                LimiterConstants.FAST_LOOKAHEAD_MS,
                LimiterConstants.FAST_HOLD_MS,
            )
        except Exception:
            raise
        finally:
            pass

    def test_all_five_presets_zero_overshoot_on_impulse_and_isp(self) -> None:
        """Verify all 5 limiter presets clamp impulses and intersample peaks under ceiling."""
        try:
            presets = WebappPresets.s_Get("limiter")
            assert len(presets) == 5
            impulse = np.zeros(1024, dtype=np.float32)
            impulse[200] = 4.0
            idx = np.arange(4800, dtype=np.float64)
            isp = (2.0 * np.sin(2.0 * math.pi * 0.25 * idx + math.pi / 4.0)).astype(np.float32)

            for preset in presets.values():
                ceiling = self.c_AsFloat(preset[LimiterParamKeys.CEILING])

                node_imp = PeakLimiterNode(sample_rate=self.RATE)
                assert node_imp.m_apply_parameter_batch(preset).m_is_ok()
                out_imp = self.c_RunBlocks(node_imp, impulse)
                assert np.isfinite(out_imp).all()
                assert TruePeakProbe.s_AssertCeiling(out_imp, ceiling, 0.05)
                assert TruePeakProbe.s_Db(out_imp) >= ceiling - self.PEAK_SHORTFALL_DB

                node_isp = PeakLimiterNode(sample_rate=self.RATE)
                assert node_isp.m_apply_parameter_batch(preset).m_is_ok()
                out_isp = self.c_RunBlocks(node_isp, isp)
                assert TruePeakProbe.s_AssertCeiling(out_isp, ceiling, 0.05)
                assert TruePeakProbe.s_Db(out_isp) >= ceiling - self.PEAK_SHORTFALL_DB
                metrics = node_isp.m_get_telemetry().m_to_dict()["custom_metrics"]
                assert metrics[LimiterTelemetryKeys.IS_LIMITING] is True
        except Exception:
            raise
        finally:
            pass

    def test_transparent_passband_below_ceiling_after_latency(self) -> None:
        """Verify sub-ceiling signals pass cleanly with unity gain and zero GR."""
        try:
            node = PeakLimiterNode(sample_rate=self.RATE)
            lat = node.m_get_latency_samples()
            assert lat == 78
            t = np.arange(4096, dtype=np.float64) / float(self.RATE)
            quiet = (0.25 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
            out = self.c_RunBlocks(node, quiet)
            np.testing.assert_allclose(out[lat:], quiet[:-lat], atol=1e-6)
            metrics = node.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert metrics[LimiterTelemetryKeys.GAIN_REDUCTION_DB] == 0.0
            assert metrics[LimiterTelemetryKeys.IS_LIMITING] is False
        except Exception:
            raise
        finally:
            pass

    def test_batch_preserves_explicit_preset_timing_and_standalone_reaction_mode(self) -> None:
        """Verify preset batch timings and standalone reactionMode toggle behavior."""
        try:
            node = PeakLimiterNode(sample_rate=self.RATE)
            loud_max: dict[str, object] = {
                LimiterParamKeys.CEILING: -0.3,
                LimiterParamKeys.LOOKAHEAD: 1.0,
                LimiterParamKeys.HOLD_MS: 0.5,
                LimiterParamKeys.RELEASE: 40.0,
                LimiterParamKeys.REACTION_MODE: LimiterReactionMode.FAST.value,
                LimiterParamKeys.TRUE_PEAK: True,
                LimiterParamKeys.AUTO_RELEASE: True,
            }
            assert node.m_apply_parameter_batch(loud_max).m_is_ok()
            params = node.m_get_all_parameters()
            assert params[LimiterParamKeys.LOOKAHEAD] == 1.0
            assert params[LimiterParamKeys.RELEASE] == 40.0
            assert node.m_get_latency_samples() == 54

            assert node.m_set_parameter(
                LimiterParamKeys.REACTION_MODE, LimiterReactionMode.SMOOTH.value
            ).m_is_ok()
            smooth_params = node.m_get_all_parameters()
            assert (
                smooth_params[LimiterParamKeys.LOOKAHEAD] == LimiterConstants.SMOOTH_LOOKAHEAD_MS
            )
            assert smooth_params[LimiterParamKeys.HOLD_MS] == LimiterConstants.SMOOTH_HOLD_MS
            assert smooth_params[LimiterParamKeys.RELEASE] == LimiterConstants.SMOOTH_RELEASE_MS
            assert node.m_get_latency_samples() == 150
        except Exception:
            raise
        finally:
            pass

    def test_mode_change_with_full_state_echo_applies_preset(self) -> None:
        """Verify echoed UI payloads still apply reactionMode preset defaults."""
        try:
            node = PeakLimiterNode(sample_rate=self.RATE)
            echo = node.m_get_all_parameters()
            echo[LimiterParamKeys.REACTION_MODE] = LimiterReactionMode.SMOOTH.value
            assert node.m_apply_parameter_batch(echo).m_is_ok()
            assert node.m_get_all_parameters()[LimiterParamKeys.REACTION_MODE] == "smooth"
            assert self.c_Timing(node) == self.c_SmoothTiming()
            assert node.m_get_latency_samples() == 150

            back = node.m_get_all_parameters()
            back[LimiterParamKeys.REACTION_MODE] = LimiterReactionMode.FAST.value
            assert node.m_apply_parameter_batch(back).m_is_ok()
            assert self.c_Timing(node) == self.c_FastTiming()
            assert node.m_get_latency_samples() == 78
        except Exception:
            raise
        finally:
            pass

    def test_mode_change_with_explicit_changed_timing_wins_over_preset(self) -> None:
        """Verify explicit changed timing overrides preset values regardless of key order."""
        try:
            node = PeakLimiterNode(sample_rate=self.RATE)
            batch: dict[str, object] = {
                LimiterParamKeys.RELEASE: 60.0,
                LimiterParamKeys.REACTION_MODE: "smooth",
            }
            assert node.m_apply_parameter_batch(batch).m_is_ok()
            release, lookahead, hold = self.c_Timing(node)
            assert release == 60.0
            assert lookahead == LimiterConstants.SMOOTH_LOOKAHEAD_MS
            assert hold == LimiterConstants.SMOOTH_HOLD_MS

            node2 = PeakLimiterNode(sample_rate=self.RATE)
            batch2: dict[str, object] = {
                LimiterParamKeys.REACTION_MODE: "smooth",
                LimiterParamKeys.RELEASE: LimiterConstants.FAST_RELEASE_MS,
                LimiterParamKeys.LOOKAHEAD: LimiterConstants.SMOOTH_LOOKAHEAD_MS,
                LimiterParamKeys.HOLD_MS: LimiterConstants.FAST_HOLD_MS,
            }
            assert node2.m_apply_parameter_batch(batch2).m_is_ok()
            assert self.c_Timing(node2) == (
                LimiterConstants.FAST_RELEASE_MS,
                LimiterConstants.SMOOTH_LOOKAHEAD_MS,
                LimiterConstants.FAST_HOLD_MS,
            )
        except Exception:
            raise
        finally:
            pass

    def test_the_rules_name_every_value_that_a_mode_sets(self) -> None:
        """An import asks the rules, so they must say what the node itself does."""
        try:
            registry = NodeRegistry()
            assert DefaultNodeCatalog.s_RegisterAll(registry).m_is_ok()
            rules = registry.m_get_parameter_rules(NodeIds.LIMITER)
            assert rules is not None
            assert rules.m_get_defaults() == PeakLimiterNode().m_get_all_parameters()
            for mode in LimiterReactionMode:
                node = PeakLimiterNode()
                other = next(item for item in LimiterReactionMode if item != mode)
                assert node.m_set_parameter(LimiterParamKeys.REACTION_MODE, other.value).m_is_ok()
                before = node.m_get_all_parameters()
                choice: dict[str, object] = {LimiterParamKeys.REACTION_MODE: mode.value}
                assert node.m_apply_parameter_batch(choice).m_is_ok()
                after = node.m_get_all_parameters()
                changed = {key: value for key, value in after.items() if value != before[key]}
                assert changed == {**choice, **rules.m_get_chosen_values(choice)}
            assert rules.m_get_chosen_values({LimiterParamKeys.RELEASE: 77.0}) == {}
        except Exception:
            raise
        finally:
            pass

    def test_unchanged_mode_does_not_touch_timing(self) -> None:
        """Verify unchanged reactionMode leaves custom timing untouched."""
        try:
            node = PeakLimiterNode(sample_rate=self.RATE)
            assert node.m_apply_parameter_batch({LimiterParamKeys.RELEASE: 55.0}).m_is_ok()
            assert node.m_apply_parameter_batch({LimiterParamKeys.REACTION_MODE: "fast"}).m_is_ok()
            assert self.c_Timing(node)[0] == 55.0
            assert node.m_set_parameter(LimiterParamKeys.REACTION_MODE, "FAST").m_is_ok()
            assert self.c_Timing(node)[0] == 55.0
            both: dict[str, object] = {
                LimiterParamKeys.REACTION_MODE: "fast",
                LimiterParamKeys.LOOKAHEAD: 2.5,
            }
            assert node.m_apply_parameter_batch(both).m_is_ok()
            assert self.c_Timing(node) == (55.0, 2.5, LimiterConstants.FAST_HOLD_MS)
        except Exception:
            raise
        finally:
            pass

    def test_invalid_mode_in_batch_rejected_without_side_effects(self) -> None:
        """Verify invalid reactionMode rejects whole batch cleanly."""
        try:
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
        except Exception:
            raise
        finally:
            pass

    def test_mode_change_with_invalid_sibling_key_is_atomic(self) -> None:
        """A valid mode change must not leak its preset timing when another key is rejected."""
        try:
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
        except Exception:
            raise
        finally:
            pass

    def test_immutability_validation_clone_and_cli_execution(self, tmp_path: Path) -> None:
        """Verify strict parameter bounds, buffer immutability, cloning, and CLI run."""
        try:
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
            np.testing.assert_array_equal(dirty, orig)  # NaN equals NaN here
            loud = self.c_RunBlocks(node, np.full(256, 0.9, dtype=np.float32))  # settle
            assert not np.array_equal(loud, np.full(256, 0.9, dtype=np.float32))
            plain = np.full(128, 0.9, dtype=np.float32)
            node.m_process(plain)
            np.testing.assert_array_equal(plain, np.full(128, 0.9, dtype=np.float32))

            assert node.m_set_parameter(LimiterParamKeys.RELEASE, 40.0).m_is_ok()
            clone = node.m_create_audition_clone()
            assert isinstance(clone, PeakLimiterNode)
            assert clone.m_get_all_parameters() == node.m_get_all_parameters()
            assert clone.m_get_all_parameters()[LimiterParamKeys.RELEASE] == 40.0
            assert clone.m_clear_parameters() is True

            in_wav = tmp_path / "in.wav"
            out_wav = tmp_path / "out.wav"
            cfg_json = tmp_path / "settings.json"
            t = np.arange(self.RATE // 4, dtype=np.float64) / float(self.RATE)
            sig = (2.0 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
            wavfile.write(str(in_wav), self.RATE, sig)
            cfg_json.write_text(
                json.dumps({"ceiling": -1.5, "reactionMode": "fast"}), encoding="utf-8"
            )
            rc = NodeCliRunner.s_Run(
                PeakLimiterNode,
                ["-i", str(in_wav), "-o", str(out_wav), "-p", str(cfg_json)],
                LimiterParamKeys,
            )
            assert rc == 0
            sr_out, rendered = wavfile.read(str(out_wav))
            assert sr_out == self.RATE
            assert np.isfinite(rendered).all()
            assert TruePeakProbe.s_AssertCeiling(rendered.astype(np.float32), -1.5, 0.05)
            assert TruePeakProbe.s_Db(rendered) >= -1.5 - self.PEAK_SHORTFALL_DB
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_RunLoud(
        cls, freq_hz: float, change: dict[str, object], change_at: int
    ) -> tuple[PeakLimiterNode, np.ndarray]:
        """Play a tone far above the ceiling and apply the change at this sample."""
        try:
            count = int(cls.RATE * cls.LOUD_SECONDS)
            t = np.arange(count, dtype=np.float64) / float(cls.RATE)
            amp = DspUnitConverter.s_DbToLinear(cls.LOUD_DBFS)
            sig = (amp * np.sin(2.0 * math.pi * freq_hz * t)).astype(np.float32)
            node = PeakLimiterNode(sample_rate=cls.RATE)
            out = np.zeros(count, dtype=np.float32)
            for pos in range(0, count, cls.BLOCK):
                if pos == change_at:
                    params = {**node.m_get_all_parameters(), **change}
                    assert node.m_apply_parameter_batch(params).m_is_ok()
                cnt = min(cls.BLOCK, count - pos)
                out[pos : pos + cnt] = node.m_process(sig[pos : pos + cnt].copy())
            return node, out
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_CheckLiveChange(cls, freq_hz: float, change: dict[str, object]) -> PeakLimiterNode:
        """The ceiling holds all the time, and after the duck the tone is as loud as it should be.

        That is as loud as in a limiter that had the change from the start, and at the ceiling.
        """
        try:
            ceiling_db = LimiterConstants.DEFAULT_CEILING_DB
            node, out = cls.c_RunLoud(freq_hz, change, cls.CHANGE_AT)
            assert np.isfinite(out).all()
            assert TruePeakProbe.s_AssertCeiling(out, ceiling_db, 0.02)
            _, fresh = cls.c_RunLoud(freq_hz, change, 0)
            tail = slice(-cls.CHANGE_AT, None)
            levels = [
                DspUnitConverter.s_LinearToDb(float(np.sqrt(np.mean(np.square(one[tail])))))
                for one in (out, fresh)
            ]
            assert abs(levels[0] - levels[1]) <= cls.LEVEL_TOLERANCE_DB, levels
            assert TruePeakProbe.s_Db(out[tail]) >= ceiling_db - cls.PEAK_SHORTFALL_DB
            return node
        except Exception:
            raise
        finally:
            pass

    def test_live_reaction_mode_change_holds_the_ceiling(self) -> None:
        """KD-005: a mid-stream mode preset must duck, rebuild, and restore without overshoot."""
        try:
            change: dict[str, object] = {
                LimiterParamKeys.REACTION_MODE: LimiterReactionMode.SMOOTH.value
            }
            for freq_hz in (180.0, 3000.0, 11000.0):
                node = self.c_CheckLiveChange(freq_hz, change)
                assert self.c_Timing(node) == self.c_SmoothTiming()
                assert node.m_get_latency_samples() == 150
        except Exception:
            raise
        finally:
            pass

    def test_live_lookahead_change_holds_the_ceiling(self) -> None:
        """KD-005: a standalone live lookahead edit must not let the delay line through."""
        try:
            for lookahead_ms in (0.5, 3.0, 5.0):
                node = self.c_CheckLiveChange(3000.0, {LimiterParamKeys.LOOKAHEAD: lookahead_ms})
                stored = node.m_get_all_parameters()[LimiterParamKeys.LOOKAHEAD]
                assert self.c_AsFloat(stored) == lookahead_ms
        except Exception:
            raise
        finally:
            pass
