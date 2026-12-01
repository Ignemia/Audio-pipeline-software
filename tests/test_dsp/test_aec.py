"""Unit tests for PBFDAF Speaker AEC, GCC-PHAT Delay Estimator, DTD & Shared-STFT Room Dereverb."""

import math
import time
import numpy as np

from src.dsp.aec import EchoCancellationNode
from src.dsp.base import NodeConfigMode, NodeImplementationStatus, StatusCode


class TestEchoCancellationNode:
    """Verifies synthetic echo convergence, delay lock, double-talk, dereverb, and latency."""

    @staticmethod
    def _make_far_end_signal(num_samples: int, seed: int = 42) -> np.ndarray:
        rng = np.random.default_rng(seed)
        # Vocal-band modulated speech-like excitation (rich broadband + harmonics)
        t = np.arange(num_samples, dtype=np.float32) / 48000.0
        env = 0.5 + 0.5 * np.sin(2.0 * math.pi * 3.2 * t)
        noise = rng.normal(0.0, 0.25, size=num_samples).astype(np.float32)
        harm = 0.2 * np.sin(2.0 * math.pi * 240.0 * t) + 0.1 * np.sin(2.0 * math.pi * 680.0 * t)
        return ((noise + harm) * env).astype(np.float32)

    @staticmethod
    def _apply_sparse_rir(ref: np.ndarray, delay_samples: int = 5280) -> np.ndarray:
        # 110 ms = 5280 samples @ 48 kHz + two room reflections
        h_len = delay_samples + 400
        h = np.zeros(h_len, dtype=np.float32)
        h[delay_samples] = 0.55
        h[delay_samples + 95] = -0.22
        h[delay_samples + 210] = 0.12
        conv = np.convolve(ref, h)[: len(ref)]
        return conv.astype(np.float32)

    def test_validation_and_basic_vs_advanced_parameter_guards(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        assert aec.get_implementation_status() == NodeImplementationStatus.IMPLEMENTED
        assert aec.set_parameter("cancelSpeakerLoop", "yes").get_code() == StatusCode.INVALID_PARAMETER
        assert aec.set_parameter("tailMs", 500.0).is_err()
        assert aec.set_parameter("delayMode", "turbo").is_err()
        assert aec.set_parameter("manualDelayMs", 400.0).is_err()
        assert aec.set_parameter("roomRt60Ms", 50.0).is_err()

        aec.set_config_mode(NodeConfigMode.ADVANCED)
        assert aec.set_parameter("tailMs", 160.0).is_ok()
        assert aec.set_parameter("delayMode", "manual").is_ok()
        assert aec.set_parameter("manualDelayMs", 45.0).is_ok()
        assert aec.set_parameter("dereverbEnabled", True).is_ok()

    def test_synthetic_delayed_rir_convergence_and_gcc_phat_lock(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        aec.set_parameter("resDepthDb", 18.0)
        aec.set_parameter("stepSize", 0.55)
        n_total = 48000 * 2  # 2.0 seconds
        ref = self._make_far_end_signal(n_total, seed=7)
        mic_echo = self._apply_sparse_rir(ref, delay_samples=5280)  # 110.0 ms

        out_blocks: list[np.ndarray] = []
        for idx in range(0, n_total, 128):
            ref_blk = ref[idx : idx + 128]
            mic_blk = mic_echo[idx : idx + 128]
            aec.set_reference_buffer(ref_blk, has_signal=True)
            out_blocks.append(aec.process(mic_blk).copy())

        telem = aec.get_telemetry().to_dict()["custom_metrics"]
        assert telem["delay_locked"] is True
        assert abs(float(telem["estimated_delay_ms"]) - 110.0) <= 2.5

        tail_mic_rms = float(np.sqrt(np.mean(np.square(mic_echo[-24000:]))))
        tail_out_rms = float(np.sqrt(np.mean(np.square(np.concatenate(out_blocks)[-24000:]))))
        measured_erle = 20.0 * math.log10(tail_mic_rms / max(tail_out_rms, 1e-9))
        assert measured_erle >= 20.0
        assert float(telem["erle_db"]) >= 15.0

    def test_double_talk_detection_preserves_near_end_voice(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        aec.set_parameter("dtdSensitivity", 0.70)
        aec.set_parameter("resDepthDb", 0.0)  # isolate linear AEC + DTD speech protection
        n_train = 48000
        ref = self._make_far_end_signal(n_train, seed=11)
        echo_only = self._apply_sparse_rir(ref, delay_samples=480)  # 10 ms

        for idx in range(0, n_train, 128):
            aec.set_reference_buffer(ref[idx : idx + 128], has_signal=True)
            aec.process(echo_only[idx : idx + 128])

        # Now inject strong near-end vocal tone alongside far-end speaker echo
        n_talk = 16384
        t = np.arange(n_talk, dtype=np.float32) / 48000.0
        near_voice = (0.45 * np.sin(2.0 * math.pi * 320.0 * t)).astype(np.float32)
        ref_talk = self._make_far_end_signal(n_talk, seed=19)
        echo_talk = self._apply_sparse_rir(ref_talk, delay_samples=480)
        mixed_mic = (echo_talk + near_voice).astype(np.float32)

        dtd_hits = 0
        out_talk: list[np.ndarray] = []
        for idx in range(0, n_talk, 128):
            aec.set_reference_buffer(ref_talk[idx : idx + 128], has_signal=True)
            res = aec.process(mixed_mic[idx : idx + 128]).copy()
            out_talk.append(res)
            if aec.get_telemetry().to_dict()["custom_metrics"]["dtd_active"] is True:
                dtd_hits += 1

        assert dtd_hits > 5
        joined_out = np.concatenate(out_talk)[-8192:]
        joined_voice = near_voice[-8192:]
        corr = float(np.dot(joined_out, joined_voice)) / (
            math.sqrt(float(np.sum(joined_out ** 2)) * float(np.sum(joined_voice ** 2))) + 1e-12
        )
        assert corr > 0.85

    def test_room_dereverb_suppresses_synthetic_reverb_tail_cleanly(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        assert aec.set_parameter("cancelSpeakerLoop", False).is_ok()
        assert aec.set_parameter("dereverbEnabled", True).is_ok()
        assert aec.set_parameter("dereverbStrength", 85.0).is_ok()
        assert aec.set_parameter("roomRt60Ms", 550.0).is_ok()

        # Synthetic dry burst followed by dense 500 ms exponential diffuse room tail
        rng = np.random.default_rng(99)
        n_total = 48000
        dry = np.zeros(n_total, dtype=np.float32)
        t_burst = np.arange(9600, dtype=np.float32) / 48000.0
        dry[:9600] = (0.4 * np.sin(2.0 * math.pi * 440.0 * t_burst)).astype(np.float32)
        ir_len = 24000
        decay_t = np.arange(ir_len, dtype=np.float32) / 48000.0
        rir = (rng.normal(0.0, 1.0, size=ir_len) * np.exp(-6.9078 * decay_t / 0.55)).astype(np.float32)
        rir /= float(np.sqrt(np.sum(rir ** 2)))
        rir[0] = 0.85
        reverb_mic = np.convolve(dry, rir)[:n_total].astype(np.float32)

        out_blocks = []
        for idx in range(0, n_total, 128):
            out_blocks.append(aec.process(reverb_mic[idx : idx + 128]).copy())

        out_sig = np.concatenate(out_blocks)
        assert np.all(np.isfinite(out_sig))
        late_in_rms = float(np.sqrt(np.mean(np.square(reverb_mic[14000:26000]))))
        late_out_rms = float(np.sqrt(np.mean(np.square(out_sig[14000:26000]))))
        reduction_db = 20.0 * math.log10(late_in_rms / max(late_out_rms, 1e-9))
        assert reduction_db >= 4.0

    def test_shadow_isolation_nan_guard_and_realtime_cpu_budget(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        clone = aec.create_audition_clone()
        assert isinstance(clone, EchoCancellationNode)
        assert clone.set_parameter("dereverbEnabled", True).is_ok()
        assert aec.get_parameter("dereverbEnabled").get_data() is False

        poison = np.array([float("nan"), float("inf")] + [0.1] * 126, dtype=np.float32)
        aec.set_reference_buffer(poison, has_signal=True)
        out = aec.process(poison)
        assert np.all(np.isfinite(out))

        # Benchmark average 128-sample block latency (< 1.5 ms comfortably inside 2.67 ms budget)
        ref_blk = self._make_far_end_signal(128, seed=3)
        mic_blk = self._make_far_end_signal(128, seed=4)
        t0 = time.perf_counter()
        blocks = 200
        for _ in range(blocks):
            aec.set_reference_buffer(ref_blk, has_signal=True)
            aec.process(mic_blk)
        avg_ms = ((time.perf_counter() - t0) / float(blocks)) * 1000.0
        assert avg_ms < 1.5

    def test_arbitrary_44100_and_64_block_sizes_no_discontinuities(self) -> None:
        from src.dsp.resampler import StreamingResampler

        for mode_label, blk_pattern in [("resamp_44100", None), ("ultra_low_64", 64)]:
            aec = EchoCancellationNode(sample_rate=48000)
            aec.set_parameter("dereverbEnabled", True)
            rs = StreamingResampler(44100, 48000)
            src_sr = 44100 if blk_pattern is None else 48000
            n_src = src_sr
            t = np.arange(n_src, dtype=np.float32) / float(src_sr)
            tone = (0.2 * np.sin(2.0 * math.pi * 260.0 * t) + 0.1 * np.sin(2.0 * math.pi * 780.0 * t)).astype(np.float32)
            step = 128 if blk_pattern is None else 64
            ins: list[np.ndarray] = []
            outs: list[np.ndarray] = []
            for idx in range(0, len(tone) - step, step):
                blk = rs.process(tone[idx : idx + step]) if blk_pattern is None else tone[idx : idx + step]
                ins.append(blk)
                aec.set_reference_buffer(np.zeros(len(blk), dtype=np.float32), has_signal=False)
                outs.append(aec.process(blk).copy())

            y_tail = np.concatenate(outs)[-16000:]
            x_tail = np.concatenate(ins)[-16000:]
            assert np.all(np.isfinite(y_tail)), f"Non-finite output for {mode_label}"
            max_jump_ratio = float(np.max(np.abs(np.diff(y_tail)))) / max(
                float(np.max(np.abs(np.diff(x_tail)))), 1e-6
            )
            assert max_jump_ratio < 1.5, f"Discontinuity spike in {mode_label}: {max_jump_ratio:.2f}x"

    def test_near_end_speech_over_louder_speakers_and_self_loopback_no_blowup(self) -> None:
        rng = np.random.default_rng(123)
        n_total = 48000 * 2
        t = np.arange(n_total, dtype=np.float32) / 48000.0
        voice = (
            0.12 * (np.sin(2.0 * math.pi * 180.0 * t) + 0.5 * np.sin(2.0 * math.pi * 540.0 * t))
        ).astype(np.float32)
        loud_spk = (0.30 * rng.normal(0.0, 1.0, size=n_total)).astype(np.float32)
        bleed = np.zeros(n_total, dtype=np.float32)
        bleed[384:] = 0.08 * loud_spk[:-384]
        mic_mix = (voice + bleed).astype(np.float32)

        aec = EchoCancellationNode(sample_rate=48000)
        outs = []
        for idx in range(0, n_total, 128):
            aec.set_reference_buffer(loud_spk[idx : idx + 128], has_signal=True)
            outs.append(aec.process(mic_mix[idx : idx + 128]).copy())

        y_tail = np.concatenate(outs)[48000:]
        m_tail = mic_mix[48000:]
        rms_in = float(np.sqrt(np.mean(np.square(m_tail))))
        rms_out = float(np.sqrt(np.mean(np.square(y_tail))))
        jump_in = float(np.max(np.abs(np.diff(m_tail))))
        jump_out = float(np.max(np.abs(np.diff(y_tail))))
        assert rms_out <= 1.05 * rms_in
        assert jump_out <= 1.8 * jump_in

        # Browser-monitor delayed self-loopback must also remain smooth without howling
        self_ref = np.zeros(n_total, dtype=np.float32)
        self_ref[1920:] = 0.7 * voice[:-1920]
        aec_self = EchoCancellationNode(sample_rate=48000)
        outs_self = []
        for idx in range(0, n_total, 128):
            aec_self.set_reference_buffer(self_ref[idx : idx + 128], has_signal=True)
            outs_self.append(aec_self.process(voice[idx : idx + 128]).copy())
        ys = np.concatenate(outs_self)[48000:]
        assert np.max(np.abs(np.diff(ys))) <= 1.8 * float(np.max(np.abs(np.diff(voice[48000:]))))

    def test_ref_active_transitions_keep_constant_stft_delay_without_glitches(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        assert aec.set_parameter("dereverbEnabled", False).is_ok()
        assert aec.set_parameter("resDepthDb", 18.0).is_ok()

        n_blocks = 80
        n_total = n_blocks * 128
        t = np.arange(n_total, dtype=np.float32) / 48000.0
        voice = (0.25 * np.sin(2.0 * math.pi * 320.0 * t)).astype(np.float32)
        zero_ref = np.zeros(128, dtype=np.float32)

        outs: list[np.ndarray] = []
        for blk_idx in range(n_blocks):
            mic_blk = voice[blk_idx * 128 : (blk_idx + 1) * 128]
            # Toggle ref_active repeatedly every 10 blocks while dereverb is OFF
            ref_on = (blk_idx // 10) % 2 == 1
            aec.set_reference_buffer(zero_ref, has_signal=ref_on)
            outs.append(aec.process(mic_blk).copy())

        y_tail = np.concatenate(outs)[1024:]
        x_tail = voice[1024:]
        assert np.all(np.isfinite(y_tail))
        jump_ratio = float(np.max(np.abs(np.diff(y_tail)))) / max(
            float(np.max(np.abs(np.diff(x_tail)))), 1e-6
        )
        assert jump_ratio < 1.35

    def test_basic_mode_batch_without_strength_still_enforces_macros(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        assert aec.set_parameter("aecStrength", 0.0).is_ok()
        res = aec.apply_parameter_batch(
            {"stepSize": 0.80, "resDepthDb": 30.0},
            mode=NodeConfigMode.BASIC,
        )
        assert res.is_ok()
        assert aec.is_aec_effective() is False
        assert float(aec.get_all_parameters()["resDepthDb"]) == 0.0

    def test_upstream_gated_silence_preserves_converged_weights_without_washout(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        aec.set_parameter("resDepthDb", 18.0)
        aec.set_parameter("stepSize", 0.55)
        n_train = 48000 * 2
        n_gated = 50 * 128
        n_resume = 24 * 128
        n_total = n_train + n_gated + n_resume
        ref = self._make_far_end_signal(n_total, seed=31)
        echo_full = self._apply_sparse_rir(ref, delay_samples=480)  # 10 ms

        # Phase 1: Converge on synthetic RIR
        for idx in range(0, n_train, 128):
            aec.set_reference_buffer(ref[idx : idx + 128], has_signal=True)
            aec.process(echo_full[idx : idx + 128])

        # Phase 2: Feed 50 blocks of upstream-gated silence (mic = 0) with active far-end speaker
        zero_mic = np.zeros(128, dtype=np.float32)
        for blk_i, idx in enumerate(range(n_train, n_train + n_gated, 128)):
            aec.set_reference_buffer(ref[idx : idx + 128], has_signal=True)
            gated_out = aec.process(zero_mic)
            if blk_i >= 5:
                assert float(np.max(np.abs(gated_out))) <= 1e-6

        # Phase 3: Immediately resume echo; weights must still cancel without washout
        resume_in: list[np.ndarray] = []
        resume_out: list[np.ndarray] = []
        for idx in range(n_train + n_gated, n_total, 128):
            mic_blk = echo_full[idx : idx + 128]
            aec.set_reference_buffer(ref[idx : idx + 128], has_signal=True)
            resume_in.append(mic_blk)
            resume_out.append(aec.process(mic_blk).copy())

        in_rms = float(np.sqrt(np.mean(np.square(np.concatenate(resume_in)))))
        out_rms = float(np.sqrt(np.mean(np.square(np.concatenate(resume_out)))))
        resumed_erle = 20.0 * math.log10(in_rms / max(out_rms, 1e-9))
        assert resumed_erle >= 12.0
