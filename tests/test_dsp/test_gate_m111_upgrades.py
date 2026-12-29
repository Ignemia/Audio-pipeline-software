"""Unit tests for NoiseGate M11.1 sidechain HPF, stationarity floor tracker, & calibration."""

import math

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode, StatusCode, TelemetryKeys
from src.dsp_math import DspUnitConverter, LevelDetectMode
from src.dsp_nodes.gate import (
    GateParamKeys,
    GateState,
    GateTelemetryKeys,
    NoiseGateNode,
)
from tests.support.gate_signal_factory import GateSignalFactory
from tests.support.sample_audio import SampleAudio
from tests.test_dsp.utils import Dsp_Set_Node_Params


class TestNoiseGateM111Upgrades:
    """Verifies M11.1 voice-band sidechain, stationarity floor tracker, calibration & WAVs."""

    def test_sidechain_rejects_237hz_fan_hum_while_opening_on_speech(self) -> None:
        """4th-order 250 Hz sidechain HPF blocks -48 dBFS 237 Hz fan hum, passes 440 Hz speech."""
        try:
            node = NoiseGateNode()
            assert node.m_set_parameter(GateParamKeys.THRESH, -48.0).m_is_ok()
            assert node.m_set_parameter(GateParamKeys.AUTO_FLOOR_MARGIN, False).m_is_ok()

            fan_hum = GateSignalFactory.s_SineRmsDbfs(-46.0, 237.3, 48000)
            outs_fan = [
                node.m_process(fan_hum[i : i + 128]).copy() for i in range(0, len(fan_hum), 128)
            ]
            assert node.m_get_gate_state() == GateState.CLOSED
            tail_fan_rms = float(np.sqrt(np.mean(np.square(np.concatenate(outs_fan)[-12000:]))))
            tail_fan_db = DspUnitConverter.s_LinearToDb(tail_fan_rms, floor_db=-160.0)
            assert tail_fan_db < -80.0

            speech = GateSignalFactory.s_SineRmsDbfs(-20.0, 440.0, 4096)
            out_sp = np.concatenate(
                [node.m_process(speech[i : i + 128]).copy() for i in range(0, len(speech), 128)]
            )
            assert node.m_get_gate_state() == GateState.OPEN
            np.testing.assert_allclose(out_sp[-512:], speech[-512:], rtol=1e-4, atol=1e-5)
        except Exception:
            raise
        finally:
            pass

    def test_sidechain_low_pass_decides_whether_hiss_opens_the_gate(self) -> None:
        """An 8 kHz hiss stays shut out with the low-pass at 1500 Hz and opens at 20000 Hz."""
        try:
            hiss = GateSignalFactory.s_SineRmsDbfs(-30.0, 8000.0, 24000)
            states: dict[float, GateState] = {}
            for lpf_hz in (1500.0, 20000.0):
                node = NoiseGateNode()
                Dsp_Set_Node_Params(
                    node,
                    {
                        GateParamKeys.THRESH: -45.0,
                        GateParamKeys.AUTO_FLOOR_MARGIN: False,
                        GateParamKeys.SIDECHAIN_LPF_HZ: lpf_hz,
                    },
                )
                for idx in range(0, len(hiss) - 127, 128):
                    node.m_process(hiss[idx : idx + 128])
                states[lpf_hz] = node.m_get_gate_state()
            assert states == {1500.0: GateState.CLOSED, 20000.0: GateState.OPEN}
        except Exception:
            raise
        finally:
            pass

    def test_anti_latch_extreme_slider_on_stationary_room_noise(self) -> None:
        """Even at extreme -54/-60 dB slider, stationarity floor guard keeps noise CLOSED."""
        try:
            node = NoiseGateNode()
            assert node.m_set_parameter(GateParamKeys.THRESH, -54.0).m_is_ok()
            assert node.m_set_parameter(GateParamKeys.CLOSE_THRESH, -60.0).m_is_ok()
            assert node.m_set_parameter(GateParamKeys.FLOOR, -80.0).m_is_ok()
            assert node.m_set_parameter(GateParamKeys.AUTO_FLOOR_MARGIN, True).m_is_ok()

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
            assert closed_frac >= 0.995, (
                f"Expected >= 99.5% CLOSED, got {closed_frac * 100:.2f}%"
            )
            out_all = np.concatenate(outs)
            out_rms_db = DspUnitConverter.s_LinearToDb(
                float(np.sqrt(np.mean(np.square(out_all[4800:])))),
                floor_db=-160.0,
            )
            assert out_rms_db < -100.0
        except Exception:
            raise
        finally:
            pass

    def test_stationarity_guard_prevents_floor_drift_during_continuous_speech(self) -> None:
        """Continuous modulated speech (> 1.2 s) must not pull noise floor upward."""
        try:
            node = NoiseGateNode()
            assert node.m_set_parameter(GateParamKeys.THRESH, -44.0).m_is_ok()

            room = GateSignalFactory.s_SineRmsDbfs(-50.0, 380.0, int(48000 * 1.2))
            for idx in range(0, len(room) - 128, 128):
                node.m_process(room[idx : idx + 128])
            cm_before = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert isinstance(cm_before, dict)
            floor_before = float(cm_before[GateTelemetryKeys.AMBIENT_FLOOR_DBFS])

            t = np.arange(48000 * 5, dtype=np.float64) / 48000.0
            carrier = 0.7 * np.sin(2.0 * math.pi * 440.0 * t) + 0.3 * np.sin(
                2.0 * math.pi * 880.0 * t
            )
            mod = 0.04 + 0.22 * (0.5 + 0.5 * np.sin(2.0 * math.pi * 4.0 * t))
            speech = (carrier * mod).astype(np.float32)

            for idx in range(0, len(speech) - 128, 128):
                node.m_process(speech[idx : idx + 128])
            cm_after = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert isinstance(cm_after, dict)
            floor_after = float(cm_after[GateTelemetryKeys.AMBIENT_FLOOR_DBFS])
            assert abs(floor_after - floor_before) < 1.5, (
                f"Floor drifted: {floor_before} -> {floor_after}"
            )
            assert node.m_get_gate_state() in (GateState.OPEN, GateState.HOLD)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("detect_mode", list(LevelDetectMode))
    def test_a_louder_fan_does_not_hold_the_gate_open(self, detect_mode: LevelDetectMode) -> None:
        """The noise floor follows a fan that rises by 15 dB in both detector modes."""
        try:
            node = NoiseGateNode()
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            settings: dict[str, object] = {
                # Below the loud fan as the side chain hears it (-52 dB), above the quiet one.
                GateParamKeys.THRESH: -58.0,
                GateParamKeys.CLOSE_THRESH: -64.0,
                GateParamKeys.DETECT_MODE: detect_mode.value,
            }
            Dsp_Set_Node_Params(node, settings)
            noise = np.random.default_rng(1).normal(0.0, 1.0, 8 * 48000)
            noise[: 2 * 48000] *= DspUnitConverter.s_DbToLinear(-60.0)
            noise[2 * 48000 :] *= DspUnitConverter.s_DbToLinear(-45.0)
            is_open: list[bool] = []
            floor_db = threshold_db = 0.0
            for idx in range(0, noise.shape[0], 1024):
                node.m_process(noise[idx : idx + 1024].astype(np.float32))
                shown = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
                assert isinstance(shown, dict)
                is_open.append(bool(shown[GateTelemetryKeys.IS_OPEN]))
                floor_db = float(str(shown[GateTelemetryKeys.AMBIENT_FLOOR_DBFS]))
                threshold_db = float(str(shown[GateTelemetryKeys.EFFECTIVE_OPEN_THRESH_DB]))
            assert any(is_open), "the fan was never loud enough to open the gate"
            # The peak detector reads steady noise 8.5 dB higher, and so does its threshold.
            margin_db = 6.5 if detect_mode == LevelDetectMode.RMS else 15.0
            assert threshold_db == pytest.approx(floor_db + margin_db, abs=0.01)
            assert float(np.mean(is_open[-2 * 48000 // 1024 :])) < 0.05
            assert floor_db > -56.0
        except Exception:
            raise
        finally:
            pass

    def test_one_click_room_calibration_sets_p95_thresholds(self) -> None:
        """Calibration takes the 95th percentile, not the mean or the maximum, and only at end."""
        try:
            node = NoiseGateNode()
            assert node.m_set_parameter(GateParamKeys.SIDECHAIN_ENABLED, False).m_is_ok()
            assert node.m_start_calibration(100.0).m_get_code() == StatusCode.INVALID_PARAMETER
            assert node.m_start_calibration(True).m_get_code() == StatusCode.INVALID_PARAMETER
            assert node.m_start_calibration(9999.0).m_get_code() == StatusCode.INVALID_PARAMETER
            before = node.m_get_all_parameters()

            assert node.m_start_calibration(600.0).m_is_ok()
            # Noise at -50 dBFS, a fifth of it at -36 dBFS (the P95) and one block at -20 dBFS.
            levels = np.full(240 * 128, DspUnitConverter.s_DbToLinear(-50.0))
            levels[60 * 128 : 108 * 128] = DspUnitConverter.s_DbToLinear(-36.0)
            levels[150 * 128 : 151 * 128] = DspUnitConverter.s_DbToLinear(-20.0)
            signs = np.random.default_rng(11).choice((-1.0, 1.0), size=levels.shape[0])
            noise = (levels * signs).astype(np.float32)
            for idx in range(0, 120 * 128, 128):
                node.m_process(noise[idx : idx + 128])
            cm = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert isinstance(cm, dict)
            assert cm[GateTelemetryKeys.IS_CALIBRATING] is True
            assert node.m_consume_calibration_result() is None
            for key in (GateParamKeys.THRESH, GateParamKeys.CLOSE_THRESH):
                assert node.m_get_all_parameters()[key] == before[key]

            for idx in range(120 * 128, noise.shape[0], 128):
                node.m_process(noise[idx : idx + 128])
            cm = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert isinstance(cm, dict)
            assert cm[GateTelemetryKeys.IS_CALIBRATING] is False
            assert cm[GateTelemetryKeys.CALIBRATION_RESULT] == "DONE"
            cal = node.m_consume_calibration_result()
            assert cal is not None
            open_cal = cal.m_get_params()[GateParamKeys.THRESH]
            close_cal = cal.m_get_params()[GateParamKeys.CLOSE_THRESH]
            assert abs(open_cal - -30.0) <= 1.0
            assert abs(close_cal - -34.0) <= 1.0
            params = node.m_get_all_parameters()
            assert abs(float(str(params[GateParamKeys.THRESH])) - open_cal) < 1e-6
            assert abs(float(str(params[GateParamKeys.CLOSE_THRESH])) - close_cal) < 1e-6
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("changed", "saved"),
        [
            ({GateParamKeys.THRESH: -20.0}, None),  # Basic: takes the close threshold with it
            ({GateParamKeys.CLOSE_THRESH: -60.0}, {GateParamKeys.THRESH}),
            ({GateParamKeys.HOLD: 90.0}, {GateParamKeys.THRESH, GateParamKeys.CLOSE_THRESH}),
        ],
    )
    def test_a_threshold_set_by_hand_is_not_saved_over(
        self, changed: dict[str, float], saved: set[str] | None
    ) -> None:
        """Set before the saver asks, it wins; the measured value that is still in use is saved."""
        try:
            node = NoiseGateNode()
            assert node.m_start_calibration(600.0).m_is_ok()
            noise = GateSignalFactory.s_SineRmsDbfs(-30.0, 500.0, int(48000 * 0.8))
            for idx in range(0, len(noise) - 128, 128):
                node.m_process(noise[idx : idx + 128])
            assert not node.m_is_calibrating()
            for key, value in changed.items():
                assert node.m_set_parameter(key, value).m_is_ok()

            result = node.m_consume_calibration_result()
            assert (None if result is None else set(result.m_get_params())) == saved
            assert node.m_consume_calibration_result() is None
        except Exception:
            raise
        finally:
            pass

    def test_reset_during_room_calibration_drops_the_measurement(self) -> None:
        """A reset half way ends the calibration: no result and the old thresholds stay."""
        try:
            node = NoiseGateNode()
            before = node.m_get_all_parameters()
            assert node.m_start_calibration(600.0).m_is_ok()
            noise = GateSignalFactory.s_SineRmsDbfs(-30.0, 500.0, int(48000 * 0.8))
            for idx in range(0, 100 * 128, 128):
                node.m_process(noise[idx : idx + 128])
            assert node.m_reset()
            for idx in range(100 * 128, len(noise) - 128, 128):
                node.m_process(noise[idx : idx + 128])

            cm = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert isinstance(cm, dict)
            assert cm[GateTelemetryKeys.IS_CALIBRATING] is False
            assert node.m_consume_calibration_result() is None
            for key in (GateParamKeys.THRESH, GateParamKeys.CLOSE_THRESH):
                assert node.m_get_all_parameters()[key] == before[key]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("outcome", ["SILENT", "UNSTEADY"])
    def test_a_calibration_refuses_a_muted_microphone_and_talking(self, outcome: str) -> None:
        """Neither is the room: the old thresholds stay, for the next session as well."""
        try:
            node = NoiseGateNode()
            before = node.m_get_all_parameters()
            speech = SampleAudio.s_Named("speaker_2_clean", 14.4).astype(np.float32)[48000:]
            sound = speech if outcome == "UNSTEADY" else np.zeros(48000, dtype=np.float32)
            assert node.m_start_calibration(900.0).m_is_ok()
            for idx in range(0, 48000 - 128, 128):
                node.m_process(sound[idx : idx + 128])

            shown = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert isinstance(shown, dict)
            assert shown[GateTelemetryKeys.CALIBRATION_RESULT] == outcome
            assert node.m_consume_calibration_result() is None
            for key in (GateParamKeys.THRESH, GateParamKeys.CLOSE_THRESH):
                assert node.m_get_all_parameters()[key] == before[key]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("is_switched_off", [True, False])
    def test_a_calibration_never_measures_a_later_moment(self, is_switched_off: bool) -> None:
        """Switched off or unwired half way, the gate drops the calibration and says so."""
        try:
            node = NoiseGateNode()
            before = node.m_get_all_parameters()
            noise = GateSignalFactory.s_SineRmsDbfs(-30.0, 500.0, 48000)
            assert node.m_start_calibration(600.0).m_is_ok()
            for idx in range(0, 100 * 128, 128):
                node.m_process(noise[idx : idx + 128])
            if is_switched_off:
                assert node.m_set_enabled(False)
                assert node.m_start_calibration(600.0).m_get_code() == StatusCode.CONFLICT
                assert node.m_set_enabled(True)
            else:
                assert node.m_resume_after_gap()
            for idx in range(0, len(noise) - 128, 128):
                node.m_process(noise[idx : idx + 128])

            shown = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert isinstance(shown, dict)
            assert shown[GateTelemetryKeys.CALIBRATION_RESULT] == "CANCELLED"
            assert shown[GateTelemetryKeys.IS_CALIBRATING] is False
            assert node.m_consume_calibration_result() is None
            for key in (GateParamKeys.THRESH, GateParamKeys.CLOSE_THRESH):
                assert node.m_get_all_parameters()[key] == before[key]
        except Exception:
            raise
        finally:
            pass

    def test_new_sidechain_rms_validation_and_real_vocal_wav(self) -> None:
        """Strict bounds validation on sidechain/rms/autoFloor params and real-WAV speech pass."""
        try:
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

            node.m_process(GateSignalFactory.s_SineRmsDbfs(-25.0, 440.0, 128))
            custom = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert isinstance(custom, dict)
            for k in (
                GateTelemetryKeys.AMBIENT_FLOOR_DBFS,
                GateTelemetryKeys.EFFECTIVE_OPEN_THRESH_DB,
                GateTelemetryKeys.EFFECTIVE_CLOSE_THRESH_DB,
                GateTelemetryKeys.IS_CALIBRATING,
                GateTelemetryKeys.SIDECHAIN_ENABLED,
            ):
                assert k in custom

            raw_v = SampleAudio.s_Named("speaker_2_clean", 14.4)
            gate_v = NoiseGateNode()
            Dsp_Set_Node_Params(
                gate_v,
                {
                    GateParamKeys.THRESH: -48.0,
                    GateParamKeys.CLOSE_THRESH: -54.0,
                },
            )
            out_v = np.zeros(len(raw_v) - (len(raw_v) % 256), dtype=np.float32)
            for idx in range(0, len(out_v), 256):
                out_v[idx : idx + 256] = gate_v.m_process(raw_v[idx : idx + 256])
            sp_corr = float(
                np.corrcoef(raw_v[48000 : 48000 * 7], out_v[48000 : 48000 * 7])[0, 1]
            )
            assert sp_corr >= 0.999, f"Real vocal correlation dropped to {sp_corr:.5f}"
            tail_rms_db = DspUnitConverter.s_LinearToDb(
                float(
                    np.sqrt(np.mean(np.square(out_v[int(48000 * 13.5) : int(48000 * 14.4)])))
                ),
                floor_db=-160.0,
            )
            assert tail_rms_db < -70.0
        except Exception:
            raise
        finally:
            pass
