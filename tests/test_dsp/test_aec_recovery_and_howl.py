"""AEC recovery, MCRA dereverb transparency, operating telemetry, and howl suppression tests."""

import math

import numpy as np
import pytest

from src.dsp_nodes.aec import (
    AecOperatingState,
    AecParamKeys,
    AecTelemetryKeys,
    ClosedLoopHowlSuppressor,
    EchoCancellationNode,
    SpectralPostFilterService,
)
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.aec_settings import AecSettings
from tests.support.sample_audio import SampleAudio
from tests.test_dsp.utils import (
    VOICE_TOLERANCE_DB,
    Aec_Apply_Sparse_Rir,
    Aec_Make_Far_End_Signal,
    Dsp_Set_Node_Params,
    Dsp_Voice_Gain_Db,
)


class TestAecRecoveryAndHowl:
    """Verifies Step 2 delay-lock supervisor recovery, Step 3 howl notch, & dereverb bias."""

    def test_near_end_speech_over_louder_speakers_and_self_loopback_no_blowup(self) -> None:
        """Verify high-level speaker bleed and self-loopback never cause filter blowup."""
        try:
            rng = np.random.default_rng(123)
            n_total = 48000 * 2
            t = np.arange(n_total, dtype=np.float32) / 48000.0
            voice = (
                0.12
                * (np.sin(2.0 * math.pi * 180.0 * t) + 0.5 * np.sin(2.0 * math.pi * 540.0 * t))
            ).astype(np.float32)
            loud_spk = (0.30 * rng.normal(0.0, 1.0, size=n_total)).astype(np.float32)
            bleed = np.zeros(n_total, dtype=np.float32)
            bleed[384:] = 0.08 * loud_spk[:-384]
            mic_mix = (voice + bleed).astype(np.float32)

            aec = EchoCancellationNode(sample_rate=48000)
            outs: list[np.ndarray] = []
            for idx in range(0, n_total, 128):
                aec.m_set_reference_buffer(loud_spk[idx : idx + 128], has_signal=True)
                outs.append(aec.m_process(mic_mix[idx : idx + 128]).copy())

            y_tail = np.concatenate(outs)[48000:]
            m_tail = mic_mix[48000:]
            rms_in = float(np.sqrt(np.mean(np.square(m_tail))))
            rms_out = float(np.sqrt(np.mean(np.square(y_tail))))
            jump_in = float(np.max(np.abs(np.diff(m_tail))))
            jump_out = float(np.max(np.abs(np.diff(y_tail))))
            assert rms_out <= 1.05 * rms_in
            assert jump_out <= 1.8 * jump_in
            level = Dsp_Voice_Gain_Db(
                np.concatenate(outs), voice, aec.m_get_latency_samples(), 48000
            )
            assert abs(level) <= VOICE_TOLERANCE_DB, level

            self_ref = np.zeros(n_total, dtype=np.float32)
            self_ref[1920:] = 0.7 * voice[:-1920]
            aec_self = EchoCancellationNode(sample_rate=48000)
            outs_self: list[np.ndarray] = []
            for idx in range(0, n_total, 128):
                aec_self.m_set_reference_buffer(self_ref[idx : idx + 128], has_signal=True)
                outs_self.append(aec_self.m_process(voice[idx : idx + 128]).copy())
            ys = np.concatenate(outs_self)[48000:]
            assert np.max(np.abs(np.diff(ys))) <= 1.8 * float(
                np.max(np.abs(np.diff(voice[48000:])))
            )
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("speaker", ["speaker_1_clean", "speaker_2_clean"])
    def test_a_voice_that_also_plays_from_the_speakers_is_not_cancelled(
        self, speaker: str
    ) -> None:
        """Listening to oneself costs the voice a few dB, never the voice.

        A real voice, because the canceller can predict steady tones from their own delayed copy
        and rightly takes them away.
        """
        try:
            voice = SampleAudio.s_Named(speaker, 6.0)
            monitor = np.zeros_like(voice)
            monitor[1920:] = 0.7 * voice[:-1920]
            aec = EchoCancellationNode(sample_rate=48000)
            outs: list[np.ndarray] = []
            for idx in range(0, voice.shape[0], 128):
                aec.m_set_reference_buffer(monitor[idx : idx + 128], has_signal=True)
                outs.append(aec.m_process(voice[idx : idx + 128]).copy())
            level = Dsp_Voice_Gain_Db(
                np.concatenate(outs), voice, aec.m_get_latency_samples(), 48000
            )
            assert -2.0 * VOICE_TOLERANCE_DB <= level <= VOICE_TOLERANCE_DB, level
        except Exception:
            raise
        finally:
            pass

    def test_dereverb_stationary_noise_transparency_and_reverb_tail_suppression(self) -> None:
        """MCRA Dereverb passes steady noise within <0.75 dB while cutting reverb tails >=5 dB."""
        try:
            sr = 48000
            rng = np.random.default_rng(123)
            steady_noise = (0.004 * rng.standard_normal(sr * 3)).astype(np.float32)

            aec = EchoCancellationNode(sample_rate=sr)
            Dsp_Set_Node_Params(
                aec,
                {
                    AecParamKeys.CANCEL_SPEAKER_LOOP: False,
                    AecParamKeys.DEREVERB_ENABLED: True,
                    AecParamKeys.DEREVERB_STRENGTH: 100.0,
                },
            )

            out_steady = np.concatenate(
                [
                    aec.m_process(steady_noise[i : i + 128]).copy()
                    for i in range(0, len(steady_noise), 128)
                ]
            )
            in_db = 20.0 * math.log10(
                float(np.sqrt(np.mean(np.square(steady_noise[sr:])))) + 1e-12
            )
            out_db = 20.0 * math.log10(
                float(np.sqrt(np.mean(np.square(out_steady[sr:])))) + 1e-12
            )
            telem_steady = aec.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert isinstance(telem_steady, dict)
            assert abs(out_db - in_db) < 0.75, (
                f"Stationary bias regression: delta={out_db - in_db:+.2f} dB"
            )
            assert float(telem_steady["dereverb_reduction_db"]) < 1.0

            aec.m_reset()
            burst = np.zeros(sr, dtype=np.float32)
            burst[12000:16800] = (0.4 * rng.standard_normal(4800)).astype(np.float32)
            rir_rev = np.zeros(24000, dtype=np.float32)
            rir_rev[0] = 1.0
            t_r = np.arange(1, 24000, dtype=np.float32) / float(sr)
            rir_rev[1:] = (
                0.25 * rng.standard_normal(23999).astype(np.float32) * np.exp(-6.9078 * t_r / 0.55)
            )
            wet = np.convolve(burst, rir_rev)[:sr].astype(np.float32) + steady_noise[:sr]
            out_wet = np.concatenate(
                [aec.m_process(wet[i : i + 128]).copy() for i in range(0, len(wet), 128)]
            )
            tail_in = float(np.sqrt(np.mean(np.square(wet[20000:34000]))))
            tail_out = float(np.sqrt(np.mean(np.square(out_wet[20384:34384]))))
            reverb_supp = 20.0 * math.log10(tail_in / max(tail_out, 1e-9))
            assert reverb_supp >= 5.0, f"Reverb tail suppression too weak: {reverb_supp:.2f} dB"
        except Exception:
            raise
        finally:
            pass

    def test_howl_suppressor_notches_feedback_tone_and_preserves_dtd_speech(self) -> None:
        """ClosedLoopHowlSuppressor notches persistent howl but protects vowels during DTD."""
        try:
            bins = 257
            howl = ClosedLoopHowlSuppressor()
            psd = np.full(bins, 1e-6, dtype=np.float32)
            psd[40] = 0.05
            out_gain = np.ones(bins, dtype=np.float32)

            for _ in range(10):
                cnt = howl.m_compute_gain(
                    psd, has_ref=True, dtd_active=True, gain_floor=0.0625, out_gain=out_gain
                )
                assert cnt == 0
                assert float(out_gain[40]) == 1.0

            howl.m_reset()
            for _ in range(8):
                howl.m_compute_gain(
                    psd, has_ref=True, dtd_active=False, gain_floor=0.0625, out_gain=out_gain
                )
            assert howl.m_get_howl_bins_attenuated() >= 1
            assert float(out_gain[40]) < 0.2
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("is_double_talk", "needed_hops"),
        [
            (False, AecConstants.HOWL_STREAK_HOPS),
            (True, AecConstants.HOWL_EMERGENCY_STREAK_HOPS),
        ],
    )
    def test_a_long_tone_is_notched_but_does_not_leave_the_notch_armed(
        self, is_double_talk: bool, needed_hops: int
    ) -> None:
        """A lasting howl stays cut, also over a click; after a pause its first hop is not."""
        try:
            howl = ClosedLoopHowlSuppressor()
            quiet = np.full(AecConstants.POST_BINS, 1e-6, dtype=np.float32)
            tone = quiet.copy()
            tone[40] = 0.05
            gains = np.ones(AecConstants.POST_BINS, dtype=np.float32)

            def Gain_After(spectrum: np.ndarray) -> float:
                """Run one hop and return the gain at the frequency of the tone."""
                try:
                    howl.m_compute_gain(spectrum, True, is_double_talk, 0.0625, gains)
                    return float(gains[40])
                except Exception:
                    raise
                finally:
                    pass

            tone_gains = [Gain_After(tone) for _ in range(3750)]  # 10 s
            assert tone_gains[: needed_hops - 1] == [1.0] * (needed_hops - 1)
            assert max(tone_gains[needed_hops - 1 :]) == 0.0625
            for _ in range(AecConstants.HOWL_STREAK_MARGIN_HOPS):
                Gain_After(quiet)
            assert Gain_After(tone) == 0.0625
            for _ in range(1875):  # 5 s
                Gain_After(quiet)
            assert Gain_After(tone) == 1.0
        except Exception:
            raise
        finally:
            pass

    def test_aec_operating_state_telemetry_idle_vs_locked(self) -> None:
        """Telemetry reports IDLE_NO_REF without loopback and LOCKED once GCC-PHAT acquires."""
        try:
            aec = EchoCancellationNode(sample_rate=48000)
            rng = np.random.default_rng(9)
            idle_mic = (0.002 * rng.standard_normal(256)).astype(np.float32)
            zero_ref = np.zeros(256, dtype=np.float32)
            aec.m_set_reference_buffer(zero_ref, has_signal=False)
            aec.m_process(idle_mic)
            cm_idle = aec.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert isinstance(cm_idle, dict)
            assert cm_idle[AecTelemetryKeys.AEC_STATE] == AecOperatingState.IDLE_NO_REF.value

            ref = Aec_Make_Far_End_Signal(48000 * 2, seed=29)
            echo = Aec_Apply_Sparse_Rir(ref, delay_samples=2400)
            for idx in range(0, len(ref), 128):
                aec.m_set_reference_buffer(ref[idx : idx + 128], has_signal=True)
                aec.m_process(echo[idx : idx + 128])
            cm_locked = aec.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert isinstance(cm_locked, dict)
            assert cm_locked[AecTelemetryKeys.AEC_STATE] == AecOperatingState.LOCKED.value
            assert AecTelemetryKeys.HOWL_BINS_SUPPRESSED in cm_locked
        except Exception:
            raise
        finally:
            pass

    def test_step2_cont_dtd_tail_edge_noncausal_recovery_and_speech_immunity(self) -> None:
        """DelayLockSupervisor recovers from continuous DTD, tail-edge, and noncausal shifts."""
        try:
            sr = 48000
            rng = np.random.default_rng(7)

            ref_cont = (0.18 * rng.standard_normal(sr * 5)).astype(np.float32)
            mic_cont = np.zeros_like(ref_cont)
            mic_cont[288 : int(sr * 1.5)] = 0.6 * ref_cont[0 : int(sr * 1.5) - 288]
            mic_cont[int(sr * 1.5) :] = 1.4 * ref_cont[int(sr * 1.5) - 7680 : sr * 5 - 7680]
            aec_cont = EchoCancellationNode(sample_rate=sr)
            for idx in range(0, len(ref_cont), 128):
                aec_cont.m_set_reference_buffer(ref_cont[idx : idx + 128], True)
                aec_cont.m_process(mic_cont[idx : idx + 128])
            cm_cont = aec_cont.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert isinstance(cm_cont, dict)
            assert abs(float(cm_cont["estimated_delay_ms"]) - 160.0) <= 2.0
            assert float(cm_cont["erle_db"]) >= 25.0
            assert cm_cont["dtd_active"] is False

            ref_tail = Aec_Make_Far_End_Signal(sr * 5, seed=15)
            mic_tail = np.zeros_like(ref_tail)
            mic_tail[288 : sr * 2] = 0.55 * ref_tail[0 : sr * 2 - 288]
            mic_tail[sr * 2 :] = (
                0.55 * ref_tail[sr * 2 - 5280 : sr * 5 - 5280]
                + 0.30 * ref_tail[sr * 2 - 6500 : sr * 5 - 6500]
            )
            aec_tail = EchoCancellationNode(sample_rate=sr)
            for idx in range(0, len(ref_tail), 128):
                aec_tail.m_set_reference_buffer(ref_tail[idx : idx + 128], True)
                aec_tail.m_process(mic_tail[idx : idx + 128])
            cm_tail = aec_tail.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert isinstance(cm_tail, dict)
            assert abs(float(cm_tail["estimated_delay_ms"]) - 110.0) <= 2.5
            assert float(cm_tail["erle_db"]) >= 20.0

            ref_nc = (0.18 * rng.standard_normal(sr * 5)).astype(np.float32)
            mic_nc = np.zeros_like(ref_nc)
            mic_nc[5280 : sr * 2] = 0.6 * ref_nc[0 : sr * 2 - 5280]
            mic_nc[sr * 2 :] = 0.9 * ref_nc[sr * 2 - 960 : sr * 5 - 960]
            aec_nc = EchoCancellationNode(sample_rate=sr)
            for idx in range(0, len(ref_nc), 128):
                aec_nc.m_set_reference_buffer(ref_nc[idx : idx + 128], True)
                aec_nc.m_process(mic_nc[idx : idx + 128])
            cm_nc = aec_nc.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert isinstance(cm_nc, dict)
            assert abs(float(cm_nc["estimated_delay_ms"]) - 20.0) <= 2.0
            assert float(cm_nc["erle_db"]) >= 25.0

            ref_dt = Aec_Make_Far_End_Signal(sr * 5, seed=21)
            echo_dt = np.zeros_like(ref_dt)
            echo_dt[480:] = 0.5 * ref_dt[:-480]
            t_dt = np.arange(sr * 5, dtype=np.float32) / float(sr)
            near_v = np.zeros_like(ref_dt)
            near_v[sr * 2 :] = (
                0.45 * np.sin(2.0 * math.pi * 320.0 * t_dt[sr * 2 :])
                + 0.15 * np.sin(2.0 * math.pi * 960.0 * t_dt[sr * 2 :])
            ).astype(np.float32)
            mic_dt = echo_dt + near_v
            aec_dt = EchoCancellationNode(sample_rate=sr)
            Dsp_Set_Node_Params(aec_dt, {AecParamKeys.RES_DEPTH_DB: 0.0})
            estimator = aec_dt.m_get_delay_estimator()
            outs_dt: list[np.ndarray] = []
            for idx in range(0, len(ref_dt), 128):
                delay_before = estimator.m_get_estimated_delay_ms()
                aec_dt.m_set_reference_buffer(ref_dt[idx : idx + 128], True)
                outs_dt.append(aec_dt.m_process(mic_dt[idx : idx + 128]).copy())
                if idx >= sr * 2:
                    assert estimator.m_is_locked()
                    assert estimator.m_get_estimated_delay_ms() == delay_before
            y_dt = np.concatenate(outs_dt)[sr * 2 + 4096 :]
            v_dt = near_v[sr * 2 + 4096 :]
            corr = float(np.dot(y_dt, v_dt)) / (
                math.sqrt(float(np.sum(y_dt**2)) * float(np.sum(v_dt**2))) + 1e-12
            )
            assert corr >= 0.90
            level = Dsp_Voice_Gain_Db(
                np.concatenate(outs_dt), near_v, aec_dt.m_get_latency_samples(), sr * 2 + 4096
            )
            assert abs(level) <= VOICE_TOLERANCE_DB, level
        except Exception:
            raise
        finally:
            pass

    def test_step3_emergency_howl_override_and_post_reset_res_fallback(self) -> None:
        """Step 3 emergency howl catches feedback under latched DTD & holds post-reset RES."""
        try:
            bins = 257
            howl = ClosedLoopHowlSuppressor()
            psd = np.full(bins, 1e-6, dtype=np.float32)
            psd[40] = 0.05
            out_gain = np.ones(bins, dtype=np.float32)
            for hop in range(20):
                cnt = howl.m_compute_gain(
                    psd, has_ref=True, dtd_active=True, gain_floor=0.0625, out_gain=out_gain
                )
                if hop < 10:
                    assert cnt == 0
                    assert float(out_gain[40]) == 1.0
            assert howl.m_get_howl_bins_attenuated() >= 1
            assert float(out_gain[40]) < 0.25

            howl.m_reset()
            psd_harm = np.full(bins, 1e-6, dtype=np.float32)
            psd_harm[12] = 0.05
            psd_harm[24] = 0.015
            psd_harm[48] = 0.003
            for _ in range(30):
                assert (
                    howl.m_compute_gain(
                        psd_harm,
                        has_ref=True,
                        dtd_active=True,
                        gain_floor=0.0625,
                        out_gain=out_gain,
                    )
                    == 0
                )
            psd_harm[12] = 0.30
            for _ in range(20):
                howl.m_compute_gain(
                    psd_harm, has_ref=True, dtd_active=True, gain_floor=0.0625, out_gain=out_gain
                )
            assert howl.m_get_howl_bins_attenuated() >= 1
            assert float(out_gain[12]) < 0.25

            sr = 48000
            rng = np.random.default_rng(5)
            post = SpectralPostFilterService(sample_rate=sr)
            post.m_configure_post_params(
                AecSettings(
                    m_res_depth_db=18.0,
                    m_gain_floor_db=-24.0,
                    m_dereverb_enabled=False,
                    m_dereverb_strength=0.0,
                    m_room_rt60_ms=450.0,
                    m_early_reflect_ms=32.0,
                )
            )
            assert post.m_notify_linear_reset() is True
            ref_sig = (0.20 * rng.standard_normal(sr)).astype(np.float32)
            err_sig = np.zeros_like(ref_sig)
            err_sig[128:] = 0.50 * ref_sig[:-128]
            zero_echo = np.zeros(128, dtype=np.float32)
            out_blk = np.zeros(128, dtype=np.float32)
            outs: list[np.ndarray] = []
            for idx in range(0, len(ref_sig), 128):
                post.m_process_hop(
                    err_hop=err_sig[idx : idx + 128],
                    echo_hop=zero_echo,
                    aec_active=True,
                    out_hop=out_blk,
                    stft_required=True,
                    dtd_active=False,
                    aligned_ref=ref_sig[idx : idx + 128],
                    linear_erle_db=0.0,
                    keep_path=False,
                )
                outs.append(out_blk.copy())
            in_rms = float(np.sqrt(np.mean(np.square(err_sig[sr // 4 :]))))
            out_rms = float(np.sqrt(np.mean(np.square(np.concatenate(outs)[sr // 4 :]))))
            supp_db = 20.0 * math.log10(in_rms / max(out_rms, 1e-12))
            assert supp_db >= 12.0
        except Exception:
            raise
        finally:
            pass
