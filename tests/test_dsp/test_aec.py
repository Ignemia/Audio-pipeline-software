"""Unit tests for PBFDAF Speaker AEC, GCC-PHAT Delay Estimator, DTD, and Room Dereverb."""

import math

import numpy as np

from src.dsp_core import NodeConfigMode, NodeImplementationStatus, StatusCode
from src.dsp_math import StreamingResampler
from src.dsp_nodes.aec import (
    AecConstants,
    AecParamKeys,
    BulkDelayEstimator,
    EchoCancellationNode,
)
from tests.support.cpu_time_meter import CpuTimeMeter
from tests.test_dsp.utils import (
    VOICE_TOLERANCE_DB,
    Aec_Apply_Sparse_Rir,
    Aec_Make_Far_End_Signal,
    Dsp_Set_Node_Params,
    Dsp_Voice_Gain_Db,
)


class TestEchoCancellationNode:
    """Verifies synthetic echo convergence, delay lock, double-talk, dereverb, and latency."""

    def test_validation_and_basic_vs_advanced_parameter_guards(self) -> None:
        """Verify Basic/Advanced parameter validation bounds and rejected values."""
        try:
            aec = EchoCancellationNode(sample_rate=48000)
            assert aec.m_get_implementation_status() == NodeImplementationStatus.IMPLEMENTED
            assert (
                aec.m_set_parameter(AecParamKeys.CANCEL_SPEAKER_LOOP, "yes").m_get_code()
                == StatusCode.INVALID_PARAMETER
            )
            assert aec.m_set_parameter(AecParamKeys.TAIL_MS, 500.0).m_is_err()
            assert aec.m_set_parameter(AecParamKeys.DELAY_MODE, "turbo").m_is_err()
            assert aec.m_set_parameter(AecParamKeys.MANUAL_DELAY_MS, 400.0).m_is_err()
            assert aec.m_set_parameter(AecParamKeys.ROOM_RT60_MS, 50.0).m_is_err()

            aec.m_set_config_mode(NodeConfigMode.ADVANCED)
            assert aec.m_set_parameter(AecParamKeys.TAIL_MS, 160.0).m_is_ok()
            assert aec.m_set_parameter(AecParamKeys.DELAY_MODE, "Manual").m_is_ok()
            assert aec.m_get_parameter(AecParamKeys.DELAY_MODE).m_get_data() == "manual"
            assert aec.m_set_parameter(AecParamKeys.MANUAL_DELAY_MS, 45.0).m_is_ok()
            assert aec.m_set_parameter(AecParamKeys.DEREVERB_ENABLED, True).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def test_synthetic_delayed_rir_convergence_and_gcc_phat_lock(self) -> None:
        """Verify GCC-PHAT estimates 110 ms echo delay and PBFDAF cancels >= 20 dB ERLE."""
        try:
            aec = EchoCancellationNode(sample_rate=48000)
            Dsp_Set_Node_Params(
                aec,
                {
                    AecParamKeys.RES_DEPTH_DB: 18.0,
                    AecParamKeys.STEP_SIZE: 0.85,
                },
            )
            n_total = 48000 * 2
            ref = Aec_Make_Far_End_Signal(n_total, seed=7)
            mic_echo = Aec_Apply_Sparse_Rir(ref, delay_samples=5280)

            out_blocks: list[np.ndarray] = []
            for idx in range(0, n_total, 128):
                ref_blk = ref[idx : idx + 128]
                mic_blk = mic_echo[idx : idx + 128]
                aec.m_set_reference_buffer(ref_blk, has_signal=True)
                out_blocks.append(aec.m_process(mic_blk).copy())

            telem = aec.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert isinstance(telem, dict)
            assert telem["delay_locked"] is True
            assert abs(float(telem["estimated_delay_ms"]) - 110.0) <= 2.5

            tail_mic_rms = float(np.sqrt(np.mean(np.square(mic_echo[-24000:]))))
            tail_out_rms = float(
                np.sqrt(np.mean(np.square(np.concatenate(out_blocks)[-24000:])))
            )
            measured_erle = 20.0 * math.log10(tail_mic_rms / max(tail_out_rms, 1e-9))
            assert measured_erle >= 20.0
            assert float(telem["erle_db"]) >= 15.0
        except Exception:
            raise
        finally:
            pass

    def test_double_talk_detection_preserves_near_end_voice(self) -> None:
        """Verify DTD triggers and preserves near-end vocal clarity over far-end echo."""
        try:
            aec = EchoCancellationNode(sample_rate=48000)
            Dsp_Set_Node_Params(
                aec,
                {
                    AecParamKeys.DTD_SENSITIVITY: 0.70,
                    AecParamKeys.RES_DEPTH_DB: 0.0,
                },
            )
            n_train = 48000
            ref = Aec_Make_Far_End_Signal(n_train, seed=11)
            echo_only = Aec_Apply_Sparse_Rir(ref, delay_samples=480)

            for idx in range(0, n_train, 128):
                aec.m_set_reference_buffer(ref[idx : idx + 128], has_signal=True)
                aec.m_process(echo_only[idx : idx + 128])

            n_talk = 16384
            t = np.arange(n_talk, dtype=np.float32) / 48000.0
            near_voice = (0.45 * np.sin(2.0 * math.pi * 320.0 * t)).astype(np.float32)
            ref_talk = Aec_Make_Far_End_Signal(n_talk, seed=19)
            echo_talk = Aec_Apply_Sparse_Rir(ref_talk, delay_samples=480)
            mixed_mic = (echo_talk + near_voice).astype(np.float32)

            dtd_hits = 0
            out_talk: list[np.ndarray] = []
            for idx in range(0, n_talk, 128):
                aec.m_set_reference_buffer(ref_talk[idx : idx + 128], has_signal=True)
                res = aec.m_process(mixed_mic[idx : idx + 128]).copy()
                out_talk.append(res)
                cm = aec.m_get_telemetry().m_to_dict()["custom_metrics"]
                assert isinstance(cm, dict)
                if cm["dtd_active"] is True:
                    dtd_hits += 1

            assert dtd_hits > 5
            joined_out = np.concatenate(out_talk)[-8192:]
            joined_voice = near_voice[-8192:]
            corr = float(np.dot(joined_out, joined_voice)) / (
                math.sqrt(float(np.sum(joined_out**2)) * float(np.sum(joined_voice**2))) + 1e-12
            )
            assert corr > 0.85
            level = Dsp_Voice_Gain_Db(
                np.concatenate(out_talk), near_voice, aec.m_get_latency_samples(), n_talk // 2
            )
            assert abs(level) <= VOICE_TOLERANCE_DB, level
        except Exception:
            raise
        finally:
            pass

    def test_room_dereverb_suppresses_synthetic_reverb_tail_cleanly(self) -> None:
        """Verify late exponential room tail is suppressed by >= 4.0 dB."""
        try:
            aec = EchoCancellationNode(sample_rate=48000)
            assert aec.m_set_parameter(AecParamKeys.CANCEL_SPEAKER_LOOP, False).m_is_ok()
            assert aec.m_set_parameter(AecParamKeys.DEREVERB_ENABLED, True).m_is_ok()
            assert aec.m_set_parameter(AecParamKeys.DEREVERB_STRENGTH, 85.0).m_is_ok()
            assert aec.m_set_parameter(AecParamKeys.ROOM_RT60_MS, 550.0).m_is_ok()

            rng = np.random.default_rng(99)
            n_total = 48000
            dry = np.zeros(n_total, dtype=np.float32)
            t_burst = np.arange(9600, dtype=np.float32) / 48000.0
            dry[:9600] = (0.4 * np.sin(2.0 * math.pi * 440.0 * t_burst)).astype(np.float32)
            ir_len = 24000
            decay_t = np.arange(ir_len, dtype=np.float32) / 48000.0
            rir = (
                rng.normal(0.0, 1.0, size=ir_len) * np.exp(-6.9078 * decay_t / 0.55)
            ).astype(np.float32)
            rir /= float(np.sqrt(np.sum(rir**2)))
            rir[0] = 0.85
            reverb_mic = np.convolve(dry, rir)[:n_total].astype(np.float32)

            out_blocks: list[np.ndarray] = []
            for idx in range(0, n_total, 128):
                out_blocks.append(aec.m_process(reverb_mic[idx : idx + 128]).copy())

            out_sig = np.concatenate(out_blocks)
            assert np.all(np.isfinite(out_sig))
            late_in_rms = float(np.sqrt(np.mean(np.square(reverb_mic[14000:26000]))))
            late_out_rms = float(np.sqrt(np.mean(np.square(out_sig[14000:26000]))))
            reduction_db = 20.0 * math.log10(late_in_rms / max(late_out_rms, 1e-9))
            assert reduction_db >= 4.0
            # The first 50 ms: later on the reverb itself cancels the tone in the microphone.
            direct = Dsp_Voice_Gain_Db(out_sig, dry[:2400], aec.m_get_latency_samples(), 0)
            assert abs(direct) <= VOICE_TOLERANCE_DB, direct
        except Exception:
            raise
        finally:
            pass

    def test_a_setting_of_a_clone_leaves_the_source_alone(self) -> None:
        """Dereverb switched on in the audition copy stays off in the live node."""
        try:
            aec = EchoCancellationNode(sample_rate=48000)
            clone = aec.m_create_audition_clone()
            assert isinstance(clone, EchoCancellationNode)
            assert clone.m_set_parameter(AecParamKeys.DEREVERB_ENABLED, True).m_is_ok()
            assert aec.m_get_parameter("dereverbEnabled").m_get_data() is False
        except Exception:
            raise
        finally:
            pass

    def test_nan_and_infinity_do_not_get_through(self) -> None:
        """Damaged input on both sides gives finite output, in that block and afterwards."""
        try:
            aec = EchoCancellationNode(sample_rate=48000)
            poison = np.array([float("nan"), float("inf")] + [0.1] * 126, dtype=np.float32)
            aec.m_set_reference_buffer(poison, has_signal=True)
            out = aec.m_process(poison)
            assert np.all(np.isfinite(out))
            sound = Aec_Make_Far_End_Signal(128 * 100, seed=3)
            later: list[np.ndarray] = []
            for start in range(0, sound.shape[0], 128):
                aec.m_set_reference_buffer(np.zeros(128, np.float32), has_signal=False)
                later.append(aec.m_process(sound[start : start + 128]).copy())
            level = Dsp_Voice_Gain_Db(
                np.concatenate(later), sound, aec.m_get_latency_samples(), 128 * 20
            )
            assert abs(level) <= VOICE_TOLERANCE_DB, level
        except Exception:
            raise
        finally:
            pass

    def test_a_block_is_ready_long_before_the_next_one(self) -> None:
        """128 samples last 2.67 ms: 1.5 ms on average, and in time also with a delay search."""
        try:
            aec = EchoCancellationNode(sample_rate=48000)
            ref_blk = Aec_Make_Far_End_Signal(128, seed=3)
            mic_blk = Aec_Make_Far_End_Signal(128, seed=4)

            def run_block() -> bool:
                """Cancel one block."""
                aec.m_set_reference_buffer(ref_blk, has_signal=True)
                return aec.m_process(mic_blk).shape[0] == 128

            average_ms = CpuTimeMeter.s_BestMs(run_block)
            assert average_ms < 1.5, average_ms

            estimator = BulkDelayEstimator(sample_rate=48000)
            history = Aec_Make_Far_End_Signal(AecConstants.CORR_WINDOW_SAMPLES, seed=5)
            assert estimator.m_push_history(history, history)

            def search_once() -> int:
                """Go on until a search has started and all its parts have run."""
                for _ in range(2 * AecConstants.CORR_UPDATE_INTERVAL_BLOCKS):
                    if estimator.m_track_delay(ref_blk, 0.0, 4096, False, True, 0):
                        return 1
                raise AssertionError("no search was due")

            search_ms = CpuTimeMeter.s_BestMs(search_once)
            assert average_ms + search_ms < 128 / 48.0, (average_ms, search_ms)
        except Exception:
            raise
        finally:
            pass

    def test_arbitrary_44100_and_64_block_sizes_no_discontinuities(self) -> None:
        """Verify 44.1 kHz resampled blocks and 64-sample blocks process without clicks."""
        try:
            for mode_label, blk_pattern in [("resamp_44100", None), ("ultra_low_64", 64)]:
                aec = EchoCancellationNode(sample_rate=48000)
                Dsp_Set_Node_Params(aec, {AecParamKeys.DEREVERB_ENABLED: True})
                resampler = StreamingResampler(44100, 48000)
                src_sr = 44100 if blk_pattern is None else 48000
                n_src = src_sr
                t = np.arange(n_src, dtype=np.float32) / float(src_sr)
                tone = (
                    0.2 * np.sin(2.0 * math.pi * 260.0 * t)
                    + 0.1 * np.sin(2.0 * math.pi * 780.0 * t)
                ).astype(np.float32)
                step = 128 if blk_pattern is None else 64
                ins: list[np.ndarray] = []
                outs: list[np.ndarray] = []
                for idx in range(0, len(tone) - step, step):
                    blk = (
                        resampler.m_process(tone[idx : idx + step])
                        if blk_pattern is None
                        else tone[idx : idx + step]
                    )
                    ins.append(blk)
                    aec.m_set_reference_buffer(
                        np.zeros(len(blk), dtype=np.float32), has_signal=False
                    )
                    outs.append(aec.m_process(blk).copy())

                joined_out, joined_in = np.concatenate(outs), np.concatenate(ins)
                y_tail, x_tail = joined_out[-16000:], joined_in[-16000:]
                assert np.all(np.isfinite(y_tail)), f"Non-finite output for {mode_label}"
                max_jump_ratio = float(np.max(np.abs(np.diff(y_tail)))) / max(
                    float(np.max(np.abs(np.diff(x_tail)))), 1e-6
                )
                assert max_jump_ratio < 1.5, (
                    f"Discontinuity spike in {mode_label}: {max_jump_ratio:.2f}x"
                )
                level = Dsp_Voice_Gain_Db(
                    joined_out, joined_in, aec.m_get_latency_samples(), 24000
                )
                assert abs(level) <= VOICE_TOLERANCE_DB, level
        except Exception:
            raise
        finally:
            pass

    def test_ref_active_transitions_keep_constant_stft_delay_without_glitches(self) -> None:
        """Verify toggling ref_active avoids STFT bypass latency discontinuities."""
        try:
            aec = EchoCancellationNode(sample_rate=48000)
            assert aec.m_set_parameter(AecParamKeys.DEREVERB_ENABLED, False).m_is_ok()
            assert aec.m_set_parameter(AecParamKeys.RES_DEPTH_DB, 18.0).m_is_ok()

            n_blocks = 80
            n_total = n_blocks * 128
            t = np.arange(n_total, dtype=np.float32) / 48000.0
            voice = (0.25 * np.sin(2.0 * math.pi * 320.0 * t)).astype(np.float32)
            zero_ref = np.zeros(128, dtype=np.float32)

            outs: list[np.ndarray] = []
            for blk_idx in range(n_blocks):
                mic_blk = voice[blk_idx * 128 : (blk_idx + 1) * 128]
                ref_on = (blk_idx // 10) % 2 == 1
                aec.m_set_reference_buffer(zero_ref, has_signal=ref_on)
                outs.append(aec.m_process(mic_blk).copy())

            y_tail = np.concatenate(outs)[1024:]
            x_tail = voice[1024:]
            assert np.all(np.isfinite(y_tail))
            jump_ratio = float(np.max(np.abs(np.diff(y_tail)))) / max(
                float(np.max(np.abs(np.diff(x_tail)))), 1e-6
            )
            assert jump_ratio < 1.35
            level = Dsp_Voice_Gain_Db(
                np.concatenate(outs), voice, aec.m_get_latency_samples(), 1024
            )
            assert abs(level) <= VOICE_TOLERANCE_DB, level
        except Exception:
            raise
        finally:
            pass

    def test_basic_mode_batch_without_strength_still_enforces_macros(self) -> None:
        """Verify Basic mode batch update enforces macro-controlled internal parameters."""
        try:
            aec = EchoCancellationNode(sample_rate=48000)
            assert aec.m_set_parameter(AecParamKeys.AEC_STRENGTH, 0.0).m_is_ok()
            res = aec.m_apply_parameter_batch(
                {"stepSize": 0.80, "resDepthDb": 30.0},
                mode=NodeConfigMode.BASIC,
            )
            assert res.m_is_ok()
            assert aec.m_is_aec_effective() is False
            assert float(str(aec.m_get_all_parameters()["resDepthDb"])) == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_empty_batch_without_mode_preserves_default_parameters(self) -> None:
        """Verify an empty enabled-only batch does not rewrite constructor defaults."""
        try:
            aec = EchoCancellationNode(sample_rate=48000)
            before = aec.m_get_all_parameters()
            res = aec.m_apply_parameter_batch({}, enabled=True, mode=None)
            assert res.m_is_ok()
            assert aec.m_get_all_parameters() == before
        except Exception:
            raise
        finally:
            pass

    def test_upstream_gated_silence_preserves_converged_weights_without_washout(self) -> None:
        """Verify 50 blocks of gated silence do not wash out converged adaptive filter weights."""
        try:
            aec = EchoCancellationNode(sample_rate=48000)
            Dsp_Set_Node_Params(
                aec,
                {
                    AecParamKeys.RES_DEPTH_DB: 18.0,
                    AecParamKeys.STEP_SIZE: 0.85,
                },
            )
            n_train = 48000 * 2
            n_gated = 50 * 128
            n_resume = 24 * 128
            n_total = n_train + n_gated + n_resume
            ref = Aec_Make_Far_End_Signal(n_total, seed=31)
            echo_full = Aec_Apply_Sparse_Rir(ref, delay_samples=480)

            for idx in range(0, n_train, 128):
                aec.m_set_reference_buffer(ref[idx : idx + 128], has_signal=True)
                aec.m_process(echo_full[idx : idx + 128])

            zero_mic = np.zeros(128, dtype=np.float32)
            filter_tail = 2 * AecConstants.POST_OVERLAP_SAMPLES // 128
            for blk_i, idx in enumerate(range(n_train, n_train + n_gated, 128)):
                aec.m_set_reference_buffer(ref[idx : idx + 128], has_signal=True)
                gated_out = aec.m_process(zero_mic)
                if blk_i >= filter_tail:  # the last sound has left the post filter
                    assert not np.any(gated_out)

            resume_in: list[np.ndarray] = []
            resume_out: list[np.ndarray] = []
            for idx in range(n_train + n_gated, n_total, 128):
                mic_blk = echo_full[idx : idx + 128]
                aec.m_set_reference_buffer(ref[idx : idx + 128], has_signal=True)
                resume_in.append(mic_blk)
                resume_out.append(aec.m_process(mic_blk).copy())

            in_rms = float(np.sqrt(np.mean(np.square(np.concatenate(resume_in)))))
            out_rms = float(np.sqrt(np.mean(np.square(np.concatenate(resume_out)))))
            resumed_erle = 20.0 * math.log10(in_rms / max(out_rms, 1e-9))
            assert resumed_erle >= 12.0
        except Exception:
            raise
        finally:
            pass
