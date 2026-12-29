"""Unit tests for CompressorNode and src/dsp_nodes/compressor/ (Task 12-001)."""

import json
import math
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from src.dsp_cli import NodeCliRunner
from src.dsp_core import DspBaseConstants, NodeConfigMode, TelemetryKeys
from src.dsp_math import DspUnitConverter, LevelMeter, SoftKneeCurve
from src.dsp_nodes.compressor import (
    CompressorBallisticsSmoother,
    CompressorConstants,
    CompressorDetectMode,
    CompressorMacroMapper,
    CompressorNode,
    CompressorParamKeys,
    CompressorPresetCatalog,
    CompressorTelemetryKeys,
    SoftKneeGainComputer,
)


class TestCompressorNode:
    """Verification of C1 soft knee, monotonicity, THD, SC-HPF, charge-form PDR, and CLI."""

    RATE: int = 48000
    BLOCK: int = 128

    @classmethod
    def c_AsFloat(cls, val: object) -> float:
        """Convert object parameter value to float with type assertion."""
        try:
            assert isinstance(val, (int, float)) and not isinstance(val, bool)
            return float(val)
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_RunBlocks(cls, node: CompressorNode, sig: np.ndarray) -> np.ndarray:
        """Process audio signal block-by-block through compressor node."""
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
    def c_Tone(cls, level_db: float, n_samples: int) -> np.ndarray:
        """Generate a 150 Hz sine wave at ``level_db`` dBFS peak amplitude."""
        try:
            t = np.arange(n_samples, dtype=np.float64) / float(cls.RATE)
            amp = DspUnitConverter.s_DbToLinear(level_db)
            return (amp * np.sin(2.0 * math.pi * 150.0 * t)).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Custom(cls, node: CompressorNode) -> dict[str, float | str | bool]:
        """Extract custom metrics map from compressor node telemetry."""
        try:
            metrics = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert isinstance(metrics, dict)
            return metrics
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Metric(cls, node: CompressorNode, key: str) -> float:
        """Extract typed float metric from compressor custom telemetry."""
        try:
            value = cls.c_Custom(node)[key]
            assert isinstance(value, float)
            return value
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_BoostAfterMs(cls, node: CompressorNode, whisper_db: float, ms: float) -> float:
        """Feed a whisper and return the published boost (dB) after ``ms`` milliseconds."""
        try:
            blocks = int(ms * cls.RATE / 1000.0) // cls.BLOCK
            sig = cls.c_Tone(whisper_db, blocks * cls.BLOCK)
            cls.c_RunBlocks(node, sig)
            return cls.c_Metric(node, CompressorTelemetryKeys.WHISPER_BOOST_DB)
        except Exception:
            raise
        finally:
            pass

    def test_soft_knee_c1_continuity_and_boundary_guards(self) -> None:
        """Verify C1 derivative continuity and hard-knee / unity-ratio boundaries."""
        try:
            x = np.linspace(-40.0, 0.0, 40001, dtype=np.float64)
            gr = np.zeros_like(x)
            scratch, mask = np.zeros_like(x), np.zeros(x.shape[0], dtype=np.bool_)
            written = SoftKneeCurve.s_ReductionInto(
                x, gr, x.shape[0], -20.0, 3.5, 6.0, scratch, mask
            )
            assert written == x.shape[0]
            y = x - gr
            dy = np.gradient(y, x)
            assert float(np.max(np.abs(np.diff(dy)))) < 1e-3
            assert abs(float(dy[0]) - 1.0) < 1e-6
            assert abs(float(dy[-1]) - (1.0 / 3.5)) < 1e-6

            gr_hard = np.zeros(3, dtype=np.float64)
            SoftKneeCurve.s_ReductionInto(
                np.array([-25.0, -20.0, -10.0]), gr_hard, 3, -20.0, 4.0, 0.0, scratch, mask
            )
            np.testing.assert_allclose(gr_hard, [0.0, 0.0, 7.5], atol=1e-9)

            gr_unity = np.ones(3, dtype=np.float64)
            SoftKneeCurve.s_ReductionInto(
                np.array([-25.0, -10.0, 0.0]), gr_unity, 3, -20.0, 1.0, 6.0, scratch, mask
            )
            np.testing.assert_array_equal(gr_unity, np.zeros(3))
        except Exception:
            raise
        finally:
            pass

    def test_all_six_presets_monotonic_and_whisper_speech_separation(self) -> None:
        """Verify all 6 compressor presets yield strictly monotonic static curves."""
        try:
            lv = np.arange(-70.0, 6.01, 0.25, dtype=np.float64)
            assert len(CompressorPresetCatalog.PRESETS) == 6
            for pid in CompressorPresetCatalog.PRESETS:
                preset = CompressorPresetCatalog.c_GetPreset(pid)
                assert preset is not None
                profile = CompressorMacroMapper.s_ResolveBasic(
                    whisper_boost_db=self.c_AsFloat(preset[CompressorParamKeys.WHISPER_BOOST]),
                    yell_tame_pct=self.c_AsFloat(preset[CompressorParamKeys.YELL_TAME]),
                    target_vol_db=self.c_AsFloat(preset[CompressorParamKeys.TARGET_VOL]),
                    knee_db=self.c_AsFloat(preset[CompressorParamKeys.KNEE]),
                    release_ms=self.c_AsFloat(preset[CompressorParamKeys.RELEASE]),
                )
                gr = np.zeros_like(lv)
                up = np.zeros_like(lv)
                scratch, mask = np.zeros_like(lv), np.zeros(lv.shape[0], dtype=np.bool_)
                SoftKneeCurve.s_ReductionInto(
                    lv,
                    gr,
                    lv.shape[0],
                    profile.m_thresh_db,
                    profile.m_ratio,
                    profile.m_knee_db,
                    scratch,
                    mask,
                )
                SoftKneeGainComputer.s_ComputeUpwardBoostInto(
                    lv,
                    up,
                    lv.shape[0],
                    profile.m_upward_max_db,
                    profile.m_upward_ratio,
                    CompressorConstants.UPWARD_THRESH_DB,
                    CompressorConstants.UPWARD_FLOOR_DB,
                    CompressorConstants.UPWARD_CUTOFF_DB,
                    scratch=scratch,
                    mask=mask,
                )
                out = lv - gr + up + profile.m_makeup_db
                assert bool(np.all(np.diff(out) > 0.0)), f"Non-monotonic curve for preset {pid}"
                out_whisper = float(np.interp(-36.0, lv, out))
                out_speech = float(np.interp(-18.0, lv, out))
                assert 7.0 <= (out_speech - out_whisper) <= 19.0
                out_silence = float(np.interp(-60.0, lv, out))
                assert (out_silence - (-60.0)) <= profile.m_makeup_db + 1e-6
        except Exception:
            raise
        finally:
            pass

    def test_zero_crossing_thd_suppressed_by_28ms_upward_rms(self) -> None:
        """Verify 150 Hz low-frequency tone THD stays below -50 dB."""
        try:
            node = CompressorNode(sample_rate=self.RATE)
            node.m_set_config_mode(NodeConfigMode.BASIC)
            preset = CompressorPresetCatalog.c_GetPreset("uniform")
            assert preset is not None
            for k, v in preset.items():
                assert node.m_set_parameter(k, v).m_is_ok()

            t = np.arange(self.RATE, dtype=np.float64) / float(self.RATE)
            amp = DspUnitConverter.s_DbToLinear(-30.0)
            tone = (amp * np.sin(2.0 * math.pi * 150.0 * t)).astype(np.float32)
            out = self.c_RunBlocks(node, tone)

            steady = out[self.RATE // 2 :]
            win = np.hanning(steady.shape[0])
            spec = np.abs(np.fft.rfft(steady * win))
            f0_bin = int(round(150.0 * steady.shape[0] / float(self.RATE)))
            fund = float(np.max(spec[f0_bin - 2 : f0_bin + 3]))
            harm_sq = sum(
                float(np.max(spec[k * f0_bin - 2 : k * f0_bin + 3])) ** 2 for k in range(2, 8)
            )
            thd_db = 20.0 * math.log10(math.sqrt(harm_sq) / max(fund, 1e-12))
            assert thd_db < -50.0
        except Exception:
            raise
        finally:
            pass

    def test_sidechain_hpf_rejects_40hz_rumble_while_compressing_1khz(self) -> None:
        """Verify 100 Hz sidechain HPF ignores sub-bass rumble while compressing speech."""
        try:
            node = CompressorNode(sample_rate=self.RATE)
            node.m_set_config_mode(NodeConfigMode.ADVANCED)
            assert node.m_set_parameter(CompressorParamKeys.THRESH, -20.0).m_is_ok()
            assert node.m_set_parameter(CompressorParamKeys.RATIO, 6.0).m_is_ok()
            assert node.m_set_parameter(CompressorParamKeys.MAKEUP, 0.0).m_is_ok()
            assert node.m_set_parameter(CompressorParamKeys.SIDECHAIN_HPF_HZ, 100.0).m_is_ok()

            t = np.arange(self.RATE // 2, dtype=np.float64) / float(self.RATE)
            amp = DspUnitConverter.s_DbToLinear(-6.0)
            rumble = (amp * np.sin(2.0 * math.pi * 40.0 * t)).astype(np.float32)
            self.c_RunBlocks(node, rumble)
            gr_40hz = abs(self.c_Metric(node, CompressorTelemetryKeys.GAIN_REDUCTION_DB))

            node.m_reset()
            vocal = (amp * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
            self.c_RunBlocks(node, vocal)
            gr_1khz = abs(self.c_Metric(node, CompressorTelemetryKeys.GAIN_REDUCTION_DB))

            assert gr_1khz > gr_40hz + 6.0

            assert node.m_set_parameter(CompressorParamKeys.SIDECHAIN_HPF_HZ, 0.0).m_is_ok()
            node.m_reset()
            self.c_RunBlocks(node, rumble)
            gr_unfiltered = abs(self.c_Metric(node, CompressorTelemetryKeys.GAIN_REDUCTION_DB))
            assert gr_unfiltered > gr_40hz + 6.0  # "off" lets the rumble drive the detector
        except Exception:
            raise
        finally:
            pass

    def test_charge_form_pdr_distinguishes_3ms_spike_from_500ms_burst(self) -> None:
        """Verify auto-release PDR holds longer after sustained bursts than brief spikes."""
        try:
            tail = int(0.4 * self.RATE)
            idx_300ms = int(0.3 * self.RATE)

            def run_burst(dur_s: float) -> float:
                """Feed constant GR step of duration ``dur_s`` and sample GR after 300 ms."""
                try:
                    b = round(dur_s * self.RATE)
                    gr_in = np.concatenate([np.full(b, 12.0), np.zeros(tail)])
                    up_in = np.zeros_like(gr_in)
                    gr_out = np.zeros_like(gr_in)
                    up_out = np.zeros_like(gr_in)
                    smoother = CompressorBallisticsSmoother(
                        sample_rate=self.RATE,
                        attack_ms=12.0,
                        release_ms=100.0,
                        auto_release=True,
                    )
                    assert (
                        smoother.m_smooth_into(gr_in, up_in, gr_out, up_out, gr_in.shape[0])
                        is True
                    )
                    return float(gr_out[b + idx_300ms])
                except Exception:
                    raise
                finally:
                    pass

            gr_short = run_burst(0.003)
            gr_long = run_burst(0.500)
            assert gr_long > gr_short + 2.0
        except Exception:
            raise
        finally:
            pass

    def test_basic_macro_anchor_advanced_pure_downward_and_lookahead_alignment(self) -> None:
        """Verify basic macro anchor, pure downward advanced mode, and lookahead latency."""
        try:
            profile = CompressorMacroMapper.s_ResolveBasic(
                whisper_boost_db=0.0, yell_tame_pct=45.0, target_vol_db=0.0
            )
            gr18 = SoftKneeCurve.s_ReductionDb(
                profile.m_thresh_db, profile.m_ratio, profile.m_knee_db, -18.0
            )
            out18 = -18.0 - gr18 + profile.m_makeup_db
            assert abs(out18 - (-16.71)) < 0.2

            node = CompressorNode(sample_rate=self.RATE)
            node.m_set_config_mode(NodeConfigMode.ADVANCED)
            assert node.m_set_parameter(CompressorParamKeys.WHISPER_BOOST, 9.0).m_is_ok()
            t = np.arange(self.RATE // 2, dtype=np.float64) / float(self.RATE)
            quiet = (
                DspUnitConverter.s_DbToLinear(-36.0) * np.sin(2.0 * math.pi * 1000.0 * t)
            ).astype(np.float32)
            self.c_RunBlocks(node, quiet)
            metrics = self.c_Custom(node)
            assert metrics[CompressorTelemetryKeys.WHISPER_BOOST_DB] == 0.0
            assert metrics[CompressorTelemetryKeys.IS_BOOSTING_WHISPERS] is False

            assert node.m_get_latency_samples() == 0
            assert node.m_set_parameter(CompressorParamKeys.LOOKAHEAD, 2.0).m_is_ok()
            assert node.m_get_latency_samples() == 96
            assert node.m_set_parameter(CompressorParamKeys.RATIO, 1.0).m_is_ok()
            assert node.m_set_parameter(CompressorParamKeys.MAKEUP, 0.0).m_is_ok()
            assert node.m_reset()
            sig = self.c_Tone(-12.0, 4096)
            np.testing.assert_allclose(self.c_RunBlocks(node, sig)[96:], sig[:-96], atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_validation_non_finite_stability_clone_and_cli_execution(
        self, tmp_path: Path
    ) -> None:
        """Verify strict parameter validation, NaN scrubbing, clones, and CLI execution."""
        try:
            node = CompressorNode(sample_rate=self.RATE)
            assert node.m_set_parameter(CompressorParamKeys.THRESH, True).m_is_err()
            assert node.m_set_parameter(CompressorParamKeys.RATIO, 0.5).m_is_err()
            assert node.m_set_parameter(CompressorParamKeys.DETECT_MODE, "invalid").m_is_err()
            assert node.m_set_parameter(CompressorParamKeys.AUTO_RELEASE, "yes").m_is_err()
            assert node.m_set_parameter(
                CompressorParamKeys.DETECT_MODE, CompressorDetectMode.PEAK.value
            ).m_is_ok()

            dirty = np.array(
                [0.0, float("nan"), float("inf"), -float("inf"), 16.0] + [0.0] * 123,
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

            assert node.m_set_parameter(CompressorParamKeys.RATIO, 6.0).m_is_ok()
            clone = node.m_create_audition_clone()
            assert isinstance(clone, CompressorNode)
            assert clone.m_get_all_parameters() == node.m_get_all_parameters()
            assert clone.m_get_all_parameters()[CompressorParamKeys.RATIO] == 6.0
            assert clone.m_clear_parameters() is True

            in_wav = tmp_path / "in.wav"
            out_wav = tmp_path / "out.wav"
            cfg_json = tmp_path / "settings.json"
            t = np.arange(self.RATE // 4, dtype=np.float64) / float(self.RATE)
            sig = (0.25 * np.sin(2.0 * math.pi * 1000.0 * t)).astype(np.float32)
            wavfile.write(str(in_wav), self.RATE, sig)
            cfg_json.write_text(json.dumps({"thresh": -20.0, "ratio": 3.5}), encoding="utf-8")
            rc = NodeCliRunner.s_Run(
                CompressorNode,
                ["-i", str(in_wav), "-o", str(out_wav), "-p", str(cfg_json)],
                CompressorParamKeys,
            )
            assert rc == 0
            sr_out, rendered = wavfile.read(str(out_wav))
            assert sr_out == self.RATE
            assert np.isfinite(rendered).all()
            assert math.isfinite(LevelMeter.s_RmsDbfs(rendered.astype(np.float32)))
        except Exception:
            raise
        finally:
            pass

    def test_reset_clears_base_and_published_telemetry(self) -> None:
        """Verify m_reset resets telemetry meters to silence without sticking."""
        try:
            node = CompressorNode(sample_rate=self.RATE)
            self.c_RunBlocks(node, self.c_Tone(-6.0, self.RATE // 2))
            assert self.c_Metric(node, CompressorTelemetryKeys.INPUT_DBFS) > -20.0
            assert self.c_Metric(node, CompressorTelemetryKeys.MOMENTARY_LUFS) > -30.0
            assert node.m_get_telemetry().m_get_execution_time_ns() > 0

            assert node.m_reset() is True

            tel = node.m_get_telemetry()
            silence = DspBaseConstants.SILENCE_DBFS
            assert tel.m_get_execution_time_ns() == 0
            assert tel.m_to_dict()[TelemetryKeys.PEAK_DBFS] == silence
            assert tel.m_to_dict()[TelemetryKeys.RMS_DBFS] == silence
            idle = self.c_Custom(node)
            assert idle[CompressorTelemetryKeys.INPUT_DBFS] == silence
            assert idle[CompressorTelemetryKeys.OUTPUT_DBFS] == silence
            assert idle[CompressorTelemetryKeys.MOMENTARY_LUFS] == silence
            assert idle[CompressorTelemetryKeys.GAIN_REDUCTION_DB] == 0.0
            assert idle[CompressorTelemetryKeys.WHISPER_BOOST_DB] == 0.0
            assert idle[CompressorTelemetryKeys.IS_COMPRESSING] is False
            assert idle[CompressorTelemetryKeys.IS_BOOSTING_WHISPERS] is False
            assert (
                idle[CompressorTelemetryKeys.TOTAL_GAIN_DB]
                == idle[CompressorTelemetryKeys.MAKEUP_DB]
            )

            self.c_RunBlocks(node, self.c_Tone(-6.0, self.BLOCK))
            assert self.c_Metric(node, CompressorTelemetryKeys.INPUT_DBFS) > -20.0
            assert node.m_get_telemetry().m_get_execution_time_ns() > 0
        except Exception:
            raise
        finally:
            pass

    def test_clear_parameters_also_clears_published_telemetry(self) -> None:
        """Verify m_clear_parameters also zeroes published telemetry."""
        try:
            node = CompressorNode(sample_rate=self.RATE)
            self.c_RunBlocks(node, self.c_Tone(-6.0, self.RATE // 4))
            assert node.m_clear_parameters() is True
            assert (
                self.c_Custom(node)[CompressorTelemetryKeys.INPUT_DBFS]
                == DspBaseConstants.SILENCE_DBFS
            )
            assert node.m_get_telemetry().m_get_execution_time_ns() == 0
        except Exception:
            raise
        finally:
            pass

    def test_upward_detector_tracks_signal_while_boost_inactive_whisper_toggle(self) -> None:
        """Loud speech, boost off over silence, boost back on keeps boost onset fast."""
        try:
            node = CompressorNode(sample_rate=self.RATE)
            node.m_set_config_mode(NodeConfigMode.BASIC)
            assert node.m_set_parameter(CompressorParamKeys.WHISPER_BOOST, 12.0).m_is_ok()
            self.c_RunBlocks(node, self.c_Tone(-12.0, self.RATE))
            assert node.m_set_parameter(CompressorParamKeys.WHISPER_BOOST, 0.0).m_is_ok()
            self.c_RunBlocks(node, self.c_Tone(-80.0, self.RATE // 2))
            assert node.m_set_parameter(CompressorParamKeys.WHISPER_BOOST, 12.0).m_is_ok()

            assert self.c_BoostAfterMs(node, -40.0, 50.0) > 4.0
        except Exception:
            raise
        finally:
            pass

    def test_upward_detector_tracks_signal_while_boost_inactive_mode_toggle(self) -> None:
        """BASIC -> ADVANCED (pure downward) over silence -> BASIC keeps detector current."""
        try:
            node = CompressorNode(sample_rate=self.RATE)
            node.m_set_config_mode(NodeConfigMode.BASIC)
            assert node.m_set_parameter(CompressorParamKeys.WHISPER_BOOST, 12.0).m_is_ok()
            self.c_RunBlocks(node, self.c_Tone(-12.0, self.RATE))
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED) is True
            self.c_RunBlocks(node, self.c_Tone(-80.0, self.RATE // 2))
            assert node.m_set_config_mode(NodeConfigMode.BASIC) is True
            assert self.c_BoostAfterMs(node, -40.0, 50.0) > 4.0
        except Exception:
            raise
        finally:
            pass
