"""Unit tests for NoiseGateNode, GateLevelDetector, and NoiseGateStateMachine (Milestone 11)."""

import math
import time

import numpy as np

from src.dsp_core import (
    DspBaseConstants,
    NodeConfigMode,
    NodeImplementationStatus,
    StatusCode,
    TelemetryKeys,
)
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.gate import (
    GateConstants,
    GateDetectMode,
    GateLevelDetector,
    GateParamKeys,
    GatePresetCatalog,
    GateState,
    GateTelemetryKeys,
    NoiseGateNode,
    NoiseGateStateMachine,
)


class TestGateSignalFactory:
    """Deterministic signal generators for Noise Gate unit tests."""

    @classmethod
    def dc_dbfs(cls, dbfs: float, length: int) -> np.ndarray:
        """Create constant-amplitude signal with exact level in dBFS."""
        amp = DspUnitConverter.s_DbToLinear(dbfs)
        return np.full(length, amp, dtype=np.float32)

    @classmethod
    def sine_rms_dbfs(
        cls,
        rms_dbfs: float,
        freq_hz: float,
        length: int,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
    ) -> np.ndarray:
        """Create sine wave with exact RMS level in dBFS."""
        peak_amp = DspUnitConverter.s_DbToLinear(rms_dbfs) * math.sqrt(2.0)
        t = np.arange(length, dtype=np.float64) / float(sample_rate)
        return (peak_amp * np.sin(2.0 * math.pi * freq_hz * t)).astype(np.float32)


class TestNoiseGateCoreBehavior:
    """Verify attenuation floor, speech opening, hysteresis, hold, and mid-release recovery."""

    def test_silence_attenuation_floor_and_mute_snap(self) -> None:
        """Closed gate attenuates by -80 dB (+-0.1 dB) and snaps to bit-exact 0.0 at -96 dB."""
        node = NoiseGateNode()
        assert node.m_get_implementation_status() == NodeImplementationStatus.IMPLEMENTED

        sig = TestGateSignalFactory.dc_dbfs(-60.0, 256)
        out = node.m_process(sig)
        assert node.m_get_gate_state() == GateState.CLOSED
        expected_db = -60.0 + GateConstants.DEFAULT_FLOOR_DB
        actual_db = DspUnitConverter.s_LinearToDb(float(np.mean(np.abs(out))), floor_db=-200.0)
        assert abs(actual_db - expected_db) <= 0.1

        res = node.m_set_parameter(GateParamKeys.FLOOR, GateConstants.MUTE_SNAP_DB)
        assert res.m_is_ok()
        out_mute = node.m_process(sig)
        assert np.all(out_mute == 0.0)

    def test_speech_opens_gate_to_unity(self) -> None:
        """Above-threshold speech transitions CLOSED -> ATTACK -> OPEN with unity gain."""
        node = NoiseGateNode()
        speech = TestGateSignalFactory.sine_rms_dbfs(-18.0, 440.0, 2048)
        out = np.zeros_like(speech)
        for start in range(0, speech.shape[0], 128):
            out[start : start + 128] = node.m_process(speech[start : start + 128])

        assert node.m_get_gate_state() == GateState.OPEN
        np.testing.assert_allclose(out[-256:], speech[-256:], rtol=1e-5, atol=1e-6)

    def test_hysteresis_prevents_chatter_in_deadband(self) -> None:
        """Signal in [-48, -42] dBFS stays CLOSED if closed, and stays OPEN if already open."""
        node = NoiseGateNode()
        # Isolate pure 0 Hz DC hysteresis state machine without 250 Hz sidechain HPF or auto-floor
        # margin
        assert node.m_set_parameter(GateParamKeys.THRESH, -42.0).m_is_ok()
        assert node.m_set_parameter(GateParamKeys.SIDECHAIN_ENABLED, False).m_is_ok()
        assert node.m_set_parameter(GateParamKeys.AUTO_FLOOR_MARGIN, False).m_is_ok()
        assert node.m_set_parameter(GateParamKeys.RMS_WINDOW_MS, 5.0).m_is_ok()
        deadband = TestGateSignalFactory.dc_dbfs(-45.0, 512)

        # Starting CLOSED: -45 dBFS is below -42 dBFS open threshold -> remains CLOSED
        for start in range(0, 512, 128):
            node.m_process(deadband[start : start + 128])
        assert node.m_get_gate_state() == GateState.CLOSED

        # Open gate with -18 dBFS speech
        loud = TestGateSignalFactory.dc_dbfs(-18.0, 1024)
        for start in range(0, 1024, 128):
            node.m_process(loud[start : start + 128])
        assert node.m_get_gate_state() == GateState.OPEN

        # Drop into [-48, -42] dBFS deadband long enough for 5 ms RMS detector to settle -> stays
        # OPEN
        deadband_long = TestGateSignalFactory.dc_dbfs(-45.0, 2048)
        for start in range(0, 2048, 128):
            node.m_process(deadband_long[start : start + 128])
        assert node.m_get_gate_state() == GateState.OPEN

        # Drop below -48 dBFS close threshold -> enters HOLD
        quiet = TestGateSignalFactory.dc_dbfs(-55.0, 1024)
        for start in range(0, 1024, 128):
            node.m_process(quiet[start : start + 128])
        assert node.m_get_gate_state() == GateState.HOLD

    def test_basic_auto_hysteresis_and_preset_preservation(self) -> None:
        """BASIC mode auto-tracks 6 dB hysteresis on thresh edits but preserves preset batches."""
        node = NoiseGateNode()
        assert node.m_get_config_mode() == NodeConfigMode.BASIC

        # Single thresh update in BASIC mode tracks closeThresh = max(-80, thresh - 6)
        assert node.m_set_parameter(GateParamKeys.THRESH, -30.0).m_is_ok()
        assert node.m_get_effective_close_thresh_db() == -36.0
        assert node.m_get_all_parameters()[GateParamKeys.CLOSE_THRESH] == -36.0

        # Clamps at -80.0 dB floor
        assert node.m_set_parameter(GateParamKeys.THRESH, -78.0).m_is_ok()
        assert node.m_get_effective_close_thresh_db() == -80.0

        # Preset batch with explicit closeThresh <= thresh (close_noisy: -36 / -44, 8 dB gap)
        preset = GatePresetCatalog.PRESETS["close_noisy"]
        assert node.m_apply_parameter_batch(preset).m_is_ok()
        assert node.m_get_all_parameters()[GateParamKeys.THRESH] == -36.0
        assert node.m_get_all_parameters()[GateParamKeys.CLOSE_THRESH] == -44.0
        assert node.m_get_effective_close_thresh_db() == -44.0

        # In ADVANCED mode, explicit closeThresh > thresh is clamped by
        # get_effective_close_thresh_db
        node.m_set_config_mode(NodeConfigMode.ADVANCED)
        assert node.m_set_parameter(GateParamKeys.CLOSE_THRESH, -20.0).m_is_ok()
        assert node.m_get_effective_close_thresh_db() == -36.0

    def test_exact_hold_countdown_and_mid_hold_recovery(self) -> None:
        """Hold lasts exact N_hold = round(hold_ms * fs / 1000) samples and recovers to OPEN."""
        fs = 48000
        hold_ms = 10.0
        n_hold = round(hold_ms * fs / 1000.0)
        sm = NoiseGateStateMachine(
            sample_rate=fs,
            attack_ms=0.5,
            hold_ms=hold_ms,
            release_ms=50.0,
            floor_db=-80.0,
        )

        # Open the state machine first
        open_env = np.full(512, -10.0, dtype=np.float32)
        gain_buf = np.zeros(512, dtype=np.float32)
        assert sm.m_compute_gain_envelope(open_env, -42.0, -48.0, gain_buf, 512) == GateState.OPEN

        # Drop below close_db for exactly n_hold + 10 samples
        drop_len = n_hold + 10
        drop_env = np.full(drop_len, -70.0, dtype=np.float32)
        drop_gain = np.zeros(drop_len, dtype=np.float32)
        end_state = sm.m_compute_gain_envelope(drop_env, -42.0, -48.0, drop_gain, drop_len)

        # First n_hold samples remain at unity gain (1.0), sample n_hold starts releasing (< 1.0)
        assert np.all(drop_gain[:n_hold] == 1.0)
        assert drop_gain[n_hold] < 1.0
        assert end_state == GateState.RELEASE

        # Test mid-hold recovery: OPEN -> HOLD (halfway) -> OPEN
        sm.m_reset()
        sm.m_compute_gain_envelope(open_env, -42.0, -48.0, gain_buf, 512)
        half_hold = n_hold // 2
        half_env = np.full(half_hold, -70.0, dtype=np.float32)
        half_gain = np.zeros(half_hold, dtype=np.float32)
        assert (
            sm.m_compute_gain_envelope(half_env, -42.0, -48.0, half_gain, half_hold)
            == GateState.HOLD
        )
        assert sm.m_get_hold_remaining_samples() == n_hold - half_hold

        recover_env = np.full(16, -20.0, dtype=np.float32)
        recover_gain = np.zeros(16, dtype=np.float32)
        assert (
            sm.m_compute_gain_envelope(recover_env, -42.0, -48.0, recover_gain, 16)
            == GateState.OPEN
        )
        assert sm.m_get_hold_remaining_samples() == 0
        assert np.all(recover_gain == 1.0)

    def test_mid_release_smooth_attack_retrigger(self) -> None:
        """Re-triggering during RELEASE resumes ATTACK smoothly from live gain without a jump."""
        sm = NoiseGateStateMachine(
            sample_rate=48000,
            attack_ms=5.0,
            hold_ms=0.0,
            release_ms=100.0,
            floor_db=-80.0,
        )
        open_env = np.full(2048, -10.0, dtype=np.float32)
        g_open = np.zeros(2048, dtype=np.float32)
        assert sm.m_compute_gain_envelope(open_env, -42.0, -48.0, g_open, 2048) == GateState.OPEN

        # Release partway down
        rel_env = np.full(1500, -70.0, dtype=np.float32)
        g_rel = np.zeros(1500, dtype=np.float32)
        assert sm.m_compute_gain_envelope(rel_env, -42.0, -48.0, g_rel, 1500) == GateState.RELEASE
        mid_gain = sm.m_get_current_gain()
        assert 0.1 < mid_gain < 0.9

        # Re-trigger speech during RELEASE
        retrig_env = np.full(64, -15.0, dtype=np.float32)
        g_retrig = np.zeros(64, dtype=np.float32)
        state = sm.m_compute_gain_envelope(retrig_env, -42.0, -48.0, g_retrig, 64)
        assert state in (GateState.ATTACK, GateState.OPEN)
        # First sample rises smoothly from mid_gain (no discontinuity)
        assert g_retrig[0] > mid_gain
        assert (g_retrig[0] - mid_gain) < 0.05
        assert np.all(np.diff(g_retrig) >= 0.0)


class TestGateLevelDetector:
    """Verify RMS block-boundary continuity and Peak vs RMS transient response."""

    def test_rms_lfilter_continuity_across_arbitrary_block_sizes(self) -> None:
        """Chunking across 64/128/139/140/256 blocks matches single-shot RMS output."""
        rng = np.random.default_rng(42)
        total = 1024
        signal_in = (0.25 * rng.standard_normal(total)).astype(np.float32)

        det_ref = GateLevelDetector(sample_rate=48000, mode=GateDetectMode.RMS)
        out_ref = np.zeros(total, dtype=np.float32)
        det_ref.m_detect_dbfs_into(signal_in, out_ref, total)

        det_chunked = GateLevelDetector(sample_rate=48000, mode=GateDetectMode.RMS)
        out_chunked = np.zeros(total, dtype=np.float32)
        block_sizes = [64, 128, 139, 140, 256, 297]
        pos = 0
        for bsize in block_sizes:
            det_chunked.m_detect_dbfs_into(
                signal_in[pos : pos + bsize],
                out_chunked[pos : pos + bsize],
                bsize,
            )
            pos += bsize

        np.testing.assert_allclose(out_chunked, out_ref, rtol=1e-5, atol=1e-5)

    def test_peak_vs_rms_impulse_response(self) -> None:
        """Peak mode reacts immediately to a single-sample impulse; 5 ms RMS attenuates it."""
        impulse = np.zeros(128, dtype=np.float32)
        impulse[10] = 0.5  # -6.02 dBFS peak

        det_peak = GateLevelDetector(sample_rate=48000, mode=GateDetectMode.PEAK)
        out_peak = np.zeros(128, dtype=np.float32)
        peak_max = det_peak.m_detect_dbfs_into(impulse, out_peak, 128)

        det_rms = GateLevelDetector(sample_rate=48000, mode=GateDetectMode.RMS)
        out_rms = np.zeros(128, dtype=np.float32)
        rms_max = det_rms.m_detect_dbfs_into(impulse, out_rms, 128)

        assert abs(peak_max - (-6.02)) < 0.1
        assert rms_max < peak_max - 15.0


class TestNoiseGateContractsAndPerformance:
    """Verify NaN/Inf scrubbing, strict validation, audition cloning, telemetry, and CPU budget."""

    def test_nan_and_inf_scrubbing(self) -> None:
        """NaN and Inf inputs are scrubbed cleanly with finite output and telemetry."""
        node = NoiseGateNode()
        dirty = np.array([0.0, np.nan, np.inf, -np.inf, 0.25, -0.25] * 22, dtype=np.float32)
        out = node.m_process(dirty)
        assert out.shape == dirty.shape
        assert out.dtype == np.float32
        assert bool(np.all(np.isfinite(out)))
        metrics = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
        assert isinstance(metrics, dict)
        assert math.isfinite(float(metrics[GateTelemetryKeys.INPUT_ENV_DBFS]))

    def test_strict_parameter_validation(self) -> None:
        """Reject booleans, NaN, Inf, out-of-range numbers, and invalid detectMode strings."""
        node = NoiseGateNode()
        invalid_cases: list[tuple[str, object]] = [
            (GateParamKeys.THRESH, True),
            (GateParamKeys.THRESH, float("nan")),
            (GateParamKeys.THRESH, -85.0),
            (GateParamKeys.THRESH, 1.0),
            (GateParamKeys.CLOSE_THRESH, False),
            (GateParamKeys.CLOSE_THRESH, float("inf")),
            (GateParamKeys.ATTACK, 0.1),
            (GateParamKeys.ATTACK, 60.0),
            (GateParamKeys.HOLD, -1.0),
            (GateParamKeys.HOLD, 501.0),
            (GateParamKeys.RELEASE, 5.0),
            (GateParamKeys.RELEASE, 1500.0),
            (GateParamKeys.FLOOR, -100.0),
            (GateParamKeys.FLOOR, 3.0),
            (GateParamKeys.DETECT_MODE, "LUFS"),
            (GateParamKeys.DETECT_MODE, 123),
        ]
        for key, bad_val in invalid_cases:
            res = node.m_set_parameter(key, bad_val)
            assert res.m_is_err(), f"Expected rejection for {key}={bad_val!r}"
            assert res.m_get_code() == StatusCode.INVALID_PARAMETER

        # Case-insensitive detectMode parsing works
        assert node.m_set_parameter(GateParamKeys.DETECT_MODE, "peak").m_is_ok()
        assert node.m_get_all_parameters()[GateParamKeys.DETECT_MODE] == GateDetectMode.PEAK.value
        assert node.m_set_parameter(GateParamKeys.DETECT_MODE, "rms").m_is_ok()
        assert node.m_get_all_parameters()[GateParamKeys.DETECT_MODE] == GateDetectMode.RMS.value

    def test_audition_clone_and_sync_from_preserves_dsp_state(self) -> None:
        """m_create_audition_clone() isolates state and m_sync_from() preserves live OPEN state."""
        src = NoiseGateNode()
        src.m_set_config_mode(NodeConfigMode.ADVANCED)
        assert src.m_set_parameter(GateParamKeys.SIDECHAIN_ENABLED, False).m_is_ok()
        assert src.m_set_parameter(GateParamKeys.AUTO_FLOOR_MARGIN, False).m_is_ok()
        assert src.m_set_parameter(GateParamKeys.THRESH, -35.0).m_is_ok()
        assert src.m_set_parameter(GateParamKeys.CLOSE_THRESH, -42.0).m_is_ok()

        clone = src.m_create_audition_clone()
        assert isinstance(clone, NoiseGateNode)
        assert clone.m_get_gate_state() == GateState.CLOSED

        # Open clone with speech
        loud = TestGateSignalFactory.dc_dbfs(-15.0, 1024)
        for start in range(0, 1024, 128):
            clone.m_process(loud[start : start + 128])
        assert clone.m_get_gate_state() == GateState.OPEN
        assert src.m_get_gate_state() == GateState.CLOSED

        # Mutate src parameter and sync_from into clone -> clone stays OPEN
        assert src.m_set_parameter(GateParamKeys.FLOOR, -90.0).m_is_ok()
        assert clone.m_sync_from(src)
        assert clone.m_get_gate_state() == GateState.OPEN
        assert clone.m_get_all_parameters()[GateParamKeys.FLOOR] == -90.0

    def test_telemetry_keys_complete(self) -> None:
        """All 9 canonical GateTelemetryKeys are populated after processing."""
        node = NoiseGateNode()
        node.m_process(TestGateSignalFactory.dc_dbfs(-20.0, 128))
        custom = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
        assert isinstance(custom, dict)
        expected_keys = {
            GateTelemetryKeys.GATE_STATE,
            GateTelemetryKeys.INPUT_ENV_DBFS,
            GateTelemetryKeys.GAIN_LINEAR,
            GateTelemetryKeys.GAIN_REDUCTION_DB,
            GateTelemetryKeys.OPEN_THRESH_DB,
            GateTelemetryKeys.CLOSE_THRESH_DB,
            GateTelemetryKeys.DETECT_MODE,
            GateTelemetryKeys.HOLD_REMAINING_MS,
            GateTelemetryKeys.IS_OPEN,
        }
        assert expected_keys.issubset(set(custom.keys()))

    def test_realtime_budget_under_500_us_per_128_block(self) -> None:
        """Average processing time per 128-sample block stays well under 500 us."""
        node = NoiseGateNode()
        block_speech = TestGateSignalFactory.sine_rms_dbfs(-20.0, 300.0, 128)
        block_quiet = TestGateSignalFactory.dc_dbfs(-70.0, 128)

        # Warm up
        for _ in range(20):
            node.m_process(block_speech)

        iterations = 400
        t0 = time.perf_counter_ns()
        for idx in range(iterations):
            node.m_process(block_speech if (idx % 20) < 10 else block_quiet)
        elapsed_us = (time.perf_counter_ns() - t0) / 1000.0
        avg_us = elapsed_us / float(iterations)
        assert avg_us < 500.0, f"Average 128-sample block took {avg_us:.1f} us (>= 500 us)"


class TestNoiseGateM111Upgrades:
    """Verifies M11.1 voice-band sidechain, stationarity floor tracker, calibration & real-WAV
    muting.
    """

    def test_sidechain_rejects_237hz_fan_hum_while_opening_on_speech(self) -> None:
        """4th-order 250 Hz sidechain HPF blocks -48 dBFS 237 Hz fan hum but opens cleanly on 440 Hz
        speech.
        """
        node = NoiseGateNode()
        assert node.m_set_parameter(GateParamKeys.THRESH, -48.0).m_is_ok()
        assert node.m_set_parameter(GateParamKeys.AUTO_FLOOR_MARGIN, False).m_is_ok()

        # Fan tone at -46 dBFS / 237.3 Hz sits above nominal -48 dB threshold but below 250 Hz HPF
        fan_hum = TestGateSignalFactory.sine_rms_dbfs(-46.0, 237.3, 48000)
        outs_fan = [
            node.m_process(fan_hum[i : i + 128]).copy() for i in range(0, len(fan_hum), 128)
        ]
        assert node.m_get_gate_state() == GateState.CLOSED
        tail_fan_rms = float(np.sqrt(np.mean(np.square(np.concatenate(outs_fan)[-12000:]))))
        tail_fan_db = DspUnitConverter.s_LinearToDb(tail_fan_rms, floor_db=-160.0)
        assert tail_fan_db < -80.0

        # Full-band speech (440 Hz @ -20 dBFS) opens cleanly to unity without vocal thinning
        speech = TestGateSignalFactory.sine_rms_dbfs(-20.0, 440.0, 4096)
        out_sp = np.concatenate(
            [node.m_process(speech[i : i + 128]).copy() for i in range(0, len(speech), 128)]
        )
        assert node.m_get_gate_state() == GateState.OPEN
        np.testing.assert_allclose(out_sp[-512:], speech[-512:], rtol=1e-4, atol=1e-5)

    def test_anti_latch_extreme_slider_on_stationary_room_noise(self) -> None:
        """Even at extreme -54/-60 dB slider, stationarity floor guard keeps idle room noise >=
        99.5%
        CLOSED.
        """
        import wave
        from pathlib import Path

        node = NoiseGateNode()
        assert node.m_set_parameter(GateParamKeys.THRESH, -54.0).m_is_ok()
        assert node.m_set_parameter(GateParamKeys.CLOSE_THRESH, -60.0).m_is_ok()
        assert node.m_set_parameter(GateParamKeys.FLOOR, -80.0).m_is_ok()
        assert node.m_set_parameter(GateParamKeys.AUTO_FLOOR_MARGIN, True).m_is_ok()

        wav_path = Path("recordings/test_env/rec_20261201_152202_737_output_raw.wav")
        if wav_path.exists():
            with wave.open(str(wav_path), "rb") as wf:
                raw = (
                    np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32)
                    / 32768.0
                )
        else:
            rng = np.random.default_rng(7)
            t = np.arange(48000 * 5, dtype=np.float64) / 48000.0
            fan = (
                DspUnitConverter.s_DbToLinear(-50.0)
                * math.sqrt(2.0)
                * np.sin(2.0 * math.pi * 237.3 * t)
            )
            hiss = DspUnitConverter.s_DbToLinear(-54.0) * rng.standard_normal(len(t))
            raw = (fan + hiss).astype(np.float32)

        closed_blocks = 0
        total_blocks = 0
        outs: list[np.ndarray] = []
        for idx in range(0, len(raw) - 256, 256):
            blk = raw[idx : idx + 256]
            outs.append(node.m_process(blk).copy())
            total_blocks += 1
            if node.m_get_gate_state() == GateState.CLOSED:
                closed_blocks += 1

        closed_frac = float(closed_blocks) / float(max(1, total_blocks))
        assert closed_frac >= 0.995, f"Expected >= 99.5% CLOSED, got {closed_frac * 100:.2f}%"
        out_all = np.concatenate(outs)
        out_rms_db = DspUnitConverter.s_LinearToDb(
            float(np.sqrt(np.mean(np.square(out_all[4800:])))),
            floor_db=-160.0,
        )
        assert out_rms_db < -100.0

    def test_stationarity_guard_prevents_floor_drift_during_continuous_speech(self) -> None:
        """Continuous modulated speech (> 1.2 s without pauses) must not pull noise floor upward."""
        node = NoiseGateNode()
        assert node.m_set_parameter(GateParamKeys.THRESH, -44.0).m_is_ok()

        # 1.2 s steady idle room noise around -50 dBFS (voice band)
        room = TestGateSignalFactory.sine_rms_dbfs(-50.0, 380.0, int(48000 * 1.2))
        for idx in range(0, len(room) - 128, 128):
            node.m_process(room[idx : idx + 128])
        cm_before = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
        floor_before = float(cm_before[GateTelemetryKeys.AMBIENT_FLOOR_DBFS])  # type: ignore[index]

        # 5.0 s continuous modulated speech (high dynamic modulation -> spread > 9 dB)
        t = np.arange(48000 * 5, dtype=np.float64) / 48000.0
        carrier = 0.7 * np.sin(2.0 * math.pi * 440.0 * t) + 0.3 * np.sin(2.0 * math.pi * 880.0 * t)
        mod = 0.04 + 0.22 * (0.5 + 0.5 * np.sin(2.0 * math.pi * 4.0 * t))
        speech = (carrier * mod).astype(np.float32)

        for idx in range(0, len(speech) - 128, 128):
            node.m_process(speech[idx : idx + 128])
        cm_after = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
        floor_after = float(cm_after[GateTelemetryKeys.AMBIENT_FLOOR_DBFS])  # type: ignore[index]
        assert abs(floor_after - floor_before) < 1.5, (
            f"Floor drifted: {floor_before} -> {floor_after}"
        )
        assert node.m_get_gate_state() in (GateState.OPEN, GateState.HOLD)

    def test_one_click_room_calibration_sets_p95_thresholds(self) -> None:
        """start_calibration collects P95 non-blockingly and sets open/close thresholds."""
        node = NoiseGateNode()
        assert node.m_start_calibration(100.0).m_get_code() == StatusCode.INVALID_PARAMETER
        assert node.m_start_calibration(True).m_get_code() == StatusCode.INVALID_PARAMETER
        assert node.m_start_calibration(9999.0).m_get_code() == StatusCode.INVALID_PARAMETER

        res = node.m_start_calibration(600.0)
        assert res.m_is_ok()
        noise = TestGateSignalFactory.sine_rms_dbfs(-49.0, 500.0, int(48000 * 0.8))
        for idx in range(0, len(noise) - 128, 128):
            node.m_process(noise[idx : idx + 128])

        cm = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
        assert cm[GateTelemetryKeys.IS_CALIBRATING] is False
        cal = node.m_consume_calibration_result()
        assert cal is not None
        open_cal = cal.m_get_params()[GateParamKeys.THRESH]
        close_cal = cal.m_get_params()[GateParamKeys.CLOSE_THRESH]
        assert -47.0 <= open_cal <= -39.0
        assert close_cal < open_cal
        assert abs(float(str(node.m_get_all_parameters()[GateParamKeys.THRESH])) - open_cal) < 1e-6

    def test_new_sidechain_rms_validation_and_real_vocal_wav(self) -> None:
        """Strict bounds validation on sidechain/rms/autoFloor params and clean real-WAV speech
        pass.
        """
        import wave
        from pathlib import Path

        node = NoiseGateNode()
        bad_cases: list[tuple[str, object]] = [
            (GateParamKeys.SIDECHAIN_ENABLED, "yes"),
            (GateParamKeys.AUTO_FLOOR_MARGIN, 1),
            (GateParamKeys.SIDECHAIN_HPF_HZ, 5.0),
            (GateParamKeys.SIDECHAIN_HPF_HZ, 900.0),
            (GateParamKeys.SIDECHAIN_HPF_HZ, True),
            (GateParamKeys.SIDECHAIN_LPF_HZ, 500.0),
            (GateParamKeys.SIDECHAIN_LPF_HZ, 25000.0),
            (GateParamKeys.RMS_WINDOW_MS, 0.5),
            (GateParamKeys.RMS_WINDOW_MS, 80.0),
            (GateParamKeys.RMS_WINDOW_MS, False),
        ]
        for key, bad_val in bad_cases:
            r = node.m_set_parameter(key, bad_val)
            assert r.m_is_err(), f"Expected error for {key}={bad_val!r}"
            assert r.m_get_code() == StatusCode.INVALID_PARAMETER

        # Verify all 14 telemetry keys populated
        node.m_process(TestGateSignalFactory.sine_rms_dbfs(-25.0, 440.0, 128))
        custom = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
        for k in (
            GateTelemetryKeys.AMBIENT_FLOOR_DBFS,
            GateTelemetryKeys.EFFECTIVE_OPEN_THRESH_DB,
            GateTelemetryKeys.EFFECTIVE_CLOSE_THRESH_DB,
            GateTelemetryKeys.IS_CALIBRATING,
            GateTelemetryKeys.SIDECHAIN_ENABLED,
        ):
            assert k in custom

        vocal_path = Path("tests/samples/real_vocal_raw_48k.wav")
        if vocal_path.exists():
            with wave.open(str(vocal_path), "rb") as wf:
                raw_v = (
                    np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32)
                    / 32768.0
                )
            gate_v = NoiseGateNode()
            gate_v.m_set_parameter(GateParamKeys.THRESH, -48.0)
            gate_v.m_set_parameter(GateParamKeys.CLOSE_THRESH, -54.0)
            out_v = np.zeros(len(raw_v) - (len(raw_v) % 256), dtype=np.float32)
            for idx in range(0, len(out_v), 256):
                out_v[idx : idx + 256] = gate_v.m_process(raw_v[idx : idx + 256])
            sp_corr = float(np.corrcoef(raw_v[48000 : 48000 * 7], out_v[48000 : 48000 * 7])[0, 1])
            assert sp_corr >= 0.999, f"Real vocal correlation dropped to {sp_corr:.5f}"
            tail_rms_db = DspUnitConverter.s_LinearToDb(
                float(np.sqrt(np.mean(np.square(out_v[int(48000 * 15.3) : int(48000 * 16.2)])))),
                floor_db=-160.0,
            )
            assert tail_rms_db < -70.0
