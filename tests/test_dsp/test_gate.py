"""Unit tests for NoiseGateNode and NoiseGateStateMachine core behavior (Milestone 11)."""

import numpy as np

from src.dsp_core import NodeConfigMode, NodeImplementationStatus
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.gate import (
    GateConstants,
    GateParamKeys,
    GateState,
    NoiseGateNode,
    NoiseGateStateMachine,
)
from tests.support.gate_signal_factory import GateSignalFactory


class TestNoiseGateCoreBehavior:
    """Verify attenuation floor, speech opening, hysteresis, hold, and mid-release recovery."""

    GLIDE_BLOCKS: int = 400  # about 2 s: ten release times

    def test_silence_attenuation_floor_and_mute_snap(self) -> None:
        """Closed gate attenuates by -40 dB, the default (+-0.1 dB); -96 dB gives bit-exact 0.0."""
        try:
            node = NoiseGateNode()
            assert node.m_get_implementation_status() == NodeImplementationStatus.IMPLEMENTED

            sig = GateSignalFactory.s_DcDbfs(-60.0, 256)
            out = node.m_process(sig)
            assert node.m_get_gate_state() == GateState.CLOSED
            expected_db = -60.0 + GateConstants.DEFAULT_FLOOR_DB
            actual_db = DspUnitConverter.s_LinearToDb(
                float(np.mean(np.abs(out))), floor_db=-200.0
            )
            assert abs(actual_db - expected_db) <= 0.1

            res = node.m_set_parameter(GateParamKeys.FLOOR, GateConstants.MUTE_SNAP_DB)
            assert res.m_is_ok()
            for _ in range(self.GLIDE_BLOCKS):  # the gain glides to a floor moved under sound
                node.m_process(sig)
            assert node.m_get_gate_state() == GateState.CLOSED
            out_mute = node.m_process(sig)
            assert np.all(out_mute == 0.0)
        except Exception:
            raise
        finally:
            pass

    def test_speech_opens_gate_to_unity(self) -> None:
        """Above-threshold speech transitions CLOSED -> ATTACK -> OPEN with unity gain."""
        try:
            node = NoiseGateNode()
            speech = GateSignalFactory.s_SineRmsDbfs(-18.0, 440.0, 2048)
            out = np.zeros_like(speech)
            for start in range(0, speech.shape[0], 128):
                out[start : start + 128] = node.m_process(speech[start : start + 128])

            assert node.m_get_gate_state() == GateState.OPEN
            np.testing.assert_allclose(out[-256:], speech[-256:], rtol=1e-5, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_hysteresis_prevents_chatter_in_deadband(self) -> None:
        """Signal in [-48, -42] dBFS stays CLOSED if closed, and stays OPEN if already open."""
        try:
            node = NoiseGateNode()
            assert node.m_set_parameter(GateParamKeys.THRESH, -42.0).m_is_ok()
            assert node.m_set_parameter(GateParamKeys.SIDECHAIN_ENABLED, False).m_is_ok()
            assert node.m_set_parameter(GateParamKeys.AUTO_FLOOR_MARGIN, False).m_is_ok()
            assert node.m_set_parameter(GateParamKeys.RMS_WINDOW_MS, 5.0).m_is_ok()
            deadband = GateSignalFactory.s_DcDbfs(-45.0, 512)

            for start in range(0, 512, 128):
                node.m_process(deadband[start : start + 128])
            assert node.m_get_gate_state() == GateState.CLOSED

            loud = GateSignalFactory.s_DcDbfs(-18.0, 1024)
            for start in range(0, 1024, 128):
                node.m_process(loud[start : start + 128])
            assert node.m_get_gate_state() == GateState.OPEN

            deadband_long = GateSignalFactory.s_DcDbfs(-45.0, 2048)
            for start in range(0, 2048, 128):
                node.m_process(deadband_long[start : start + 128])
            assert node.m_get_gate_state() == GateState.OPEN

            quiet = GateSignalFactory.s_DcDbfs(-55.0, 1024)
            for start in range(0, 1024, 128):
                node.m_process(quiet[start : start + 128])
            assert node.m_get_gate_state() == GateState.HOLD
        except Exception:
            raise
        finally:
            pass

    def test_basic_auto_hysteresis_and_preset_preservation(self) -> None:
        """BASIC mode auto-tracks 6 dB hysteresis on thresh edits but preserves preset batches."""
        try:
            node = NoiseGateNode()
            assert node.m_get_config_mode() == NodeConfigMode.BASIC

            assert node.m_set_parameter(GateParamKeys.THRESH, -30.0).m_is_ok()
            assert node.m_get_effective_close_thresh_db() == -36.0
            assert node.m_get_all_parameters()[GateParamKeys.CLOSE_THRESH] == -36.0

            assert node.m_set_parameter(GateParamKeys.THRESH, -78.0).m_is_ok()
            assert node.m_get_effective_close_thresh_db() == -80.0

            preset: dict[str, object] = {
                GateParamKeys.THRESH: -36.0,
                GateParamKeys.CLOSE_THRESH: -44.0,
            }
            assert node.m_apply_parameter_batch(preset).m_is_ok()
            assert node.m_get_all_parameters()[GateParamKeys.THRESH] == -36.0
            assert node.m_get_all_parameters()[GateParamKeys.CLOSE_THRESH] == -44.0
            assert node.m_get_effective_close_thresh_db() == -44.0

            node.m_set_config_mode(NodeConfigMode.ADVANCED)
            assert node.m_set_parameter(GateParamKeys.CLOSE_THRESH, -20.0).m_is_ok()
            assert node.m_get_effective_close_thresh_db() == -36.0
        except Exception:
            raise
        finally:
            pass

    def test_exact_hold_countdown_and_mid_hold_recovery(self) -> None:
        """Hold lasts exact N_hold = round(hold_ms * fs / 1000) samples and recovers to OPEN."""
        try:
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

            open_env = np.full(512, -10.0, dtype=np.float32)
            gain_buf = np.zeros(512, dtype=np.float32)
            assert (
                sm.m_compute_gain_envelope(open_env, -42.0, -48.0, gain_buf, 512)
                == GateState.OPEN
            )

            drop_len = n_hold + 10
            drop_env = np.full(drop_len, -70.0, dtype=np.float32)
            drop_gain = np.zeros(drop_len, dtype=np.float32)
            end_state = sm.m_compute_gain_envelope(drop_env, -42.0, -48.0, drop_gain, drop_len)

            assert np.all(drop_gain[:n_hold] == 1.0)
            assert drop_gain[n_hold] < 1.0
            assert end_state == GateState.RELEASE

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
        except Exception:
            raise
        finally:
            pass

    def test_mid_release_smooth_attack_retrigger(self) -> None:
        """Re-triggering during RELEASE resumes ATTACK smoothly from live gain without a jump."""
        try:
            sm = NoiseGateStateMachine(
                sample_rate=48000,
                attack_ms=5.0,
                hold_ms=0.0,
                release_ms=100.0,
                floor_db=-80.0,
            )
            open_env = np.full(2048, -10.0, dtype=np.float32)
            g_open = np.zeros(2048, dtype=np.float32)
            assert (
                sm.m_compute_gain_envelope(open_env, -42.0, -48.0, g_open, 2048) == GateState.OPEN
            )

            rel_env = np.full(1500, -70.0, dtype=np.float32)
            g_rel = np.zeros(1500, dtype=np.float32)
            assert (
                sm.m_compute_gain_envelope(rel_env, -42.0, -48.0, g_rel, 1500)
                == GateState.RELEASE
            )
            mid_gain = sm.m_get_current_gain()
            assert 0.1 < mid_gain < 0.9

            retrig_env = np.full(64, -15.0, dtype=np.float32)
            g_retrig = np.zeros(64, dtype=np.float32)
            state = sm.m_compute_gain_envelope(retrig_env, -42.0, -48.0, g_retrig, 64)
            assert state in (GateState.ATTACK, GateState.OPEN)
            assert g_retrig[0] > mid_gain
            assert (g_retrig[0] - mid_gain) < 0.05
            assert np.all(np.diff(g_retrig) >= 0.0)
        except Exception:
            raise
        finally:
            pass

    def test_thresholds_of_a_batch_do_not_depend_on_key_order(self) -> None:
        """An explicit closeThresh survives the Basic hysteresis, even one above thresh."""
        try:
            pair: dict[str, object] = {
                GateParamKeys.CLOSE_THRESH: -20.0,
                GateParamKeys.THRESH: -40.0,
            }
            stored: list[object] = []
            for batch in (pair, dict(reversed(pair.items()))):
                node = NoiseGateNode()
                assert node.m_apply_parameter_batch(batch, mode=NodeConfigMode.BASIC).m_is_ok()
                stored.append(
                    tuple(
                        node.m_parameters[key]
                        for key in (GateParamKeys.THRESH, GateParamKeys.CLOSE_THRESH)
                    )
                )
            assert stored == [(-40.0, -20.0), (-40.0, -20.0)]
        except Exception:
            raise
        finally:
            pass
