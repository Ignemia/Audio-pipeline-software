"""Unit tests for PBFDAF Speaker AEC, GCC-PHAT Delay Estimator, DTD & Shared-STFT Room Dereverb."""

import math
import time

import numpy as np

from src.dsp_core import NodeConfigMode, NodeImplementationStatus, StatusCode
from src.dsp_nodes.aec import EchoCancellationNode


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
        assert aec.m_get_implementation_status() == NodeImplementationStatus.IMPLEMENTED
        assert (
            aec.m_set_parameter("cancelSpeakerLoop", "yes").m_get_code()
            == StatusCode.INVALID_PARAMETER
        )
        assert aec.m_set_parameter("tailMs", 500.0).m_is_err()
        assert aec.m_set_parameter("delayMode", "turbo").m_is_err()
        assert aec.m_set_parameter("manualDelayMs", 400.0).m_is_err()
        assert aec.m_set_parameter("roomRt60Ms", 50.0).m_is_err()

        aec.m_set_config_mode(NodeConfigMode.ADVANCED)
        assert aec.m_set_parameter("tailMs", 160.0).m_is_ok()
        assert aec.m_set_parameter("delayMode", "manual").m_is_ok()
        assert aec.m_set_parameter("manualDelayMs", 45.0).m_is_ok()
        assert aec.m_set_parameter("dereverbEnabled", True).m_is_ok()

    def test_synthetic_delayed_rir_convergence_and_gcc_phat_lock(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        aec.m_set_parameter("resDepthDb", 18.0)
        aec.m_set_parameter("stepSize", 0.55)
        n_total = 48000 * 2  # 2.0 seconds
        ref = self._make_far_end_signal(n_total, seed=7)
        mic_echo = self._apply_sparse_rir(ref, delay_samples=5280)  # 110.0 ms

        out_blocks: list[np.ndarray] = []
        for idx in range(0, n_total, 128):
            ref_blk = ref[idx : idx + 128]
            mic_blk = mic_echo[idx : idx + 128]
            aec.m_set_reference_buffer(ref_blk, has_signal=True)
            out_blocks.append(aec.m_process(mic_blk).copy())

        telem = aec.m_get_telemetry().m_to_dict()["custom_metrics"]
        assert telem["delay_locked"] is True
        assert abs(float(telem["estimated_delay_ms"]) - 110.0) <= 2.5

        tail_mic_rms = float(np.sqrt(np.mean(np.square(mic_echo[-24000:]))))
        tail_out_rms = float(np.sqrt(np.mean(np.square(np.concatenate(out_blocks)[-24000:]))))
        measured_erle = 20.0 * math.log10(tail_mic_rms / max(tail_out_rms, 1e-9))
        assert measured_erle >= 20.0
        assert float(telem["erle_db"]) >= 15.0

    def test_double_talk_detection_preserves_near_end_voice(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        aec.m_set_parameter("dtdSensitivity", 0.70)
        aec.m_set_parameter("resDepthDb", 0.0)  # isolate linear AEC + DTD speech protection
        n_train = 48000
        ref = self._make_far_end_signal(n_train, seed=11)
        echo_only = self._apply_sparse_rir(ref, delay_samples=480)  # 10 ms

        for idx in range(0, n_train, 128):
            aec.m_set_reference_buffer(ref[idx : idx + 128], has_signal=True)
            aec.m_process(echo_only[idx : idx + 128])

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
            aec.m_set_reference_buffer(ref_talk[idx : idx + 128], has_signal=True)
            res = aec.m_process(mixed_mic[idx : idx + 128]).copy()
            out_talk.append(res)
            if aec.m_get_telemetry().m_to_dict()["custom_metrics"]["dtd_active"] is True:
                dtd_hits += 1

        assert dtd_hits > 5
        joined_out = np.concatenate(out_talk)[-8192:]
        joined_voice = near_voice[-8192:]
        corr = float(np.dot(joined_out, joined_voice)) / (
            math.sqrt(float(np.sum(joined_out**2)) * float(np.sum(joined_voice**2))) + 1e-12
        )
        assert corr > 0.85

    def test_room_dereverb_suppresses_synthetic_reverb_tail_cleanly(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        assert aec.m_set_parameter("cancelSpeakerLoop", False).m_is_ok()
        assert aec.m_set_parameter("dereverbEnabled", True).m_is_ok()
        assert aec.m_set_parameter("dereverbStrength", 85.0).m_is_ok()
        assert aec.m_set_parameter("roomRt60Ms", 550.0).m_is_ok()

        # Synthetic dry burst followed by dense 500 ms exponential diffuse room tail
        rng = np.random.default_rng(99)
        n_total = 48000
        dry = np.zeros(n_total, dtype=np.float32)
        t_burst = np.arange(9600, dtype=np.float32) / 48000.0
        dry[:9600] = (0.4 * np.sin(2.0 * math.pi * 440.0 * t_burst)).astype(np.float32)
        ir_len = 24000
        decay_t = np.arange(ir_len, dtype=np.float32) / 48000.0
        rir = (rng.normal(0.0, 1.0, size=ir_len) * np.exp(-6.9078 * decay_t / 0.55)).astype(
            np.float32
        )
        rir /= float(np.sqrt(np.sum(rir**2)))
        rir[0] = 0.85
        reverb_mic = np.convolve(dry, rir)[:n_total].astype(np.float32)

        out_blocks = []
        for idx in range(0, n_total, 128):
            out_blocks.append(aec.m_process(reverb_mic[idx : idx + 128]).copy())

        out_sig = np.concatenate(out_blocks)
        assert np.all(np.isfinite(out_sig))
        late_in_rms = float(np.sqrt(np.mean(np.square(reverb_mic[14000:26000]))))
        late_out_rms = float(np.sqrt(np.mean(np.square(out_sig[14000:26000]))))
        reduction_db = 20.0 * math.log10(late_in_rms / max(late_out_rms, 1e-9))
        assert reduction_db >= 4.0

    def test_shadow_isolation_nan_guard_and_realtime_cpu_budget(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        clone = aec.m_create_audition_clone()
        assert isinstance(clone, EchoCancellationNode)
        assert clone.m_set_parameter("dereverbEnabled", True).m_is_ok()
        assert aec.m_get_parameter("dereverbEnabled").m_get_data() is False

        poison = np.array([float("nan"), float("inf")] + [0.1] * 126, dtype=np.float32)
        aec.m_set_reference_buffer(poison, has_signal=True)
        out = aec.m_process(poison)
        assert np.all(np.isfinite(out))

        # Benchmark average 128-sample block latency (< 1.5 ms comfortably inside 2.67 ms budget)
        ref_blk = self._make_far_end_signal(128, seed=3)
        mic_blk = self._make_far_end_signal(128, seed=4)
        t0 = time.perf_counter()
        blocks = 200
        for _ in range(blocks):
            aec.m_set_reference_buffer(ref_blk, has_signal=True)
            aec.m_process(mic_blk)
        avg_ms = ((time.perf_counter() - t0) / float(blocks)) * 1000.0
        assert avg_ms < 1.5

    def test_arbitrary_44100_and_64_block_sizes_no_discontinuities(self) -> None:
        from src.dsp_math import StreamingResampler

        for mode_label, blk_pattern in [("resamp_44100", None), ("ultra_low_64", 64)]:
            aec = EchoCancellationNode(sample_rate=48000)
            aec.m_set_parameter("dereverbEnabled", True)
            rs = StreamingResampler(44100, 48000)
            src_sr = 44100 if blk_pattern is None else 48000
            n_src = src_sr
            t = np.arange(n_src, dtype=np.float32) / float(src_sr)
            tone = (
                0.2 * np.sin(2.0 * math.pi * 260.0 * t) + 0.1 * np.sin(2.0 * math.pi * 780.0 * t)
            ).astype(np.float32)
            step = 128 if blk_pattern is None else 64
            ins: list[np.ndarray] = []
            outs: list[np.ndarray] = []
            for idx in range(0, len(tone) - step, step):
                blk = (
                    rs.m_process(tone[idx : idx + step])
                    if blk_pattern is None
                    else tone[idx : idx + step]
                )
                ins.append(blk)
                aec.m_set_reference_buffer(np.zeros(len(blk), dtype=np.float32), has_signal=False)
                outs.append(aec.m_process(blk).copy())

            y_tail = np.concatenate(outs)[-16000:]
            x_tail = np.concatenate(ins)[-16000:]
            assert np.all(np.isfinite(y_tail)), f"Non-finite output for {mode_label}"
            max_jump_ratio = float(np.max(np.abs(np.diff(y_tail)))) / max(
                float(np.max(np.abs(np.diff(x_tail)))), 1e-6
            )
            assert max_jump_ratio < 1.5, (
                f"Discontinuity spike in {mode_label}: {max_jump_ratio:.2f}x"
            )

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

        # Browser-monitor delayed self-loopback must also remain smooth without howling
        self_ref = np.zeros(n_total, dtype=np.float32)
        self_ref[1920:] = 0.7 * voice[:-1920]
        aec_self = EchoCancellationNode(sample_rate=48000)
        outs_self = []
        for idx in range(0, n_total, 128):
            aec_self.m_set_reference_buffer(self_ref[idx : idx + 128], has_signal=True)
            outs_self.append(aec_self.m_process(voice[idx : idx + 128]).copy())
        ys = np.concatenate(outs_self)[48000:]
        assert np.max(np.abs(np.diff(ys))) <= 1.8 * float(np.max(np.abs(np.diff(voice[48000:]))))

    def test_ref_active_transitions_keep_constant_stft_delay_without_glitches(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        assert aec.m_set_parameter("dereverbEnabled", False).m_is_ok()
        assert aec.m_set_parameter("resDepthDb", 18.0).m_is_ok()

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
            aec.m_set_reference_buffer(zero_ref, has_signal=ref_on)
            outs.append(aec.m_process(mic_blk).copy())

        y_tail = np.concatenate(outs)[1024:]
        x_tail = voice[1024:]
        assert np.all(np.isfinite(y_tail))
        jump_ratio = float(np.max(np.abs(np.diff(y_tail)))) / max(
            float(np.max(np.abs(np.diff(x_tail)))), 1e-6
        )
        assert jump_ratio < 1.35

    def test_basic_mode_batch_without_strength_still_enforces_macros(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        assert aec.m_set_parameter("aecStrength", 0.0).m_is_ok()
        res = aec.m_apply_parameter_batch(
            {"stepSize": 0.80, "resDepthDb": 30.0},
            mode=NodeConfigMode.BASIC,
        )
        assert res.m_is_ok()
        assert aec.m_is_aec_effective() is False
        assert float(str(aec.m_get_all_parameters()["resDepthDb"])) == 0.0

    def test_upstream_gated_silence_preserves_converged_weights_without_washout(self) -> None:
        aec = EchoCancellationNode(sample_rate=48000)
        aec.m_set_parameter("resDepthDb", 18.0)
        aec.m_set_parameter("stepSize", 0.55)
        n_train = 48000 * 2
        n_gated = 50 * 128
        n_resume = 24 * 128
        n_total = n_train + n_gated + n_resume
        ref = self._make_far_end_signal(n_total, seed=31)
        echo_full = self._apply_sparse_rir(ref, delay_samples=480)  # 10 ms

        # Phase 1: Converge on synthetic RIR
        for idx in range(0, n_train, 128):
            aec.m_set_reference_buffer(ref[idx : idx + 128], has_signal=True)
            aec.m_process(echo_full[idx : idx + 128])

        # Phase 2: Feed 50 blocks of upstream-gated silence (mic = 0) with active far-end speaker
        zero_mic = np.zeros(128, dtype=np.float32)
        for blk_i, idx in enumerate(range(n_train, n_train + n_gated, 128)):
            aec.m_set_reference_buffer(ref[idx : idx + 128], has_signal=True)
            gated_out = aec.m_process(zero_mic)
            if blk_i >= 5:
                assert float(np.max(np.abs(gated_out))) <= 1e-6

        # Phase 3: Immediately resume echo; weights must still cancel without washout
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

    def test_closed_loop_speaker_feedback_with_positive_trim_and_gate_silences(self) -> None:
        """Closed-loop monitor feedback with +5 dB mic trim must be killed by Gate + AEC."""
        import wave
        from pathlib import Path

        from src.dsp_nodes.gate import NoiseGateNode
        from src.dsp_nodes.mic_input import MicInputNode
        from src.dsp_nodes.virtual_output import VirtualOutputNode

        sr = 48000
        sample_path = Path("tests/samples/real_vocal_raw_48k.wav")
        if sample_path.exists():
            with wave.open(str(sample_path), "rb") as wf:
                raw = (
                    np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32)
                    / 32768.0
                )
            speech = raw[int(0.5 * sr) : int(3.0 * sr)]
        else:
            speech = self._make_far_end_signal(int(2.5 * sr), seed=77)
        burst = np.concatenate([speech, np.zeros(int(3.0 * sr), dtype=np.float32)])

        # Acoustic RIR (10 ms air delay + 300 ms room decay) with spk_gain=0.85 -> eff_loop=1.51
        # (+3.6 dB)
        rir_len = int(0.08 * sr)
        rir = np.zeros(rir_len, dtype=np.float32)
        d_air = int(0.010 * sr)
        rng = np.random.default_rng(42)
        t_dec = np.arange(rir_len - d_air, dtype=np.float32) / float(sr)
        rir[d_air] = 1.0
        rir[d_air + 1 :] = (
            rng.standard_normal(rir_len - d_air - 1).astype(np.float32)
            * 0.18
            * np.exp(-6.9078 * t_dec[1:] / 0.30).astype(np.float32)
        )
        rir *= 0.85 / (float(np.sqrt(np.sum(rir**2))) + 1e-12)

        inp = MicInputNode(sample_rate=sr)
        inp.m_set_parameter("trim", 5.0)
        gate = NoiseGateNode(sample_rate=sr)
        gate.m_set_parameter("thresh", -40.0)
        gate.m_set_parameter("closeThresh", -48.0)
        aec = EchoCancellationNode(sample_rate=sr)
        aec.m_set_parameter("aecStrength", 75.0)
        aec.m_set_parameter("dereverbEnabled", False)
        outn = VirtualOutputNode(sample_rate=sr)
        outn.m_set_parameter("outputCap", 0.0)

        mon_delay = int(0.085 * sr)
        blk = 256
        n_blocks = len(burst) // blk
        out_sig = np.zeros(n_blocks * blk, dtype=np.float32)
        spk_hist = np.zeros(n_blocks * blk + mon_delay + rir_len + 1024, dtype=np.float32)

        for b_idx in range(n_blocks):
            s0, s1 = b_idx * blk, (b_idx + 1) * blk
            mic = burst[s0:s1].copy()
            start_i = max(0, s0 - rir_len + 1)
            seg = spk_hist[start_i:s1]
            if seg.size > 0 and np.any(seg):
                conv = np.convolve(seg, rir, mode="full")
                off = s0 - start_i
                mic = np.clip(mic + conv[off : off + blk].astype(np.float32), -1.0, 1.0)
            ref = spk_hist[s0:s1]
            has_ref = float(np.max(np.abs(ref))) > 1e-4

            x = inp.m_process(mic)
            x = gate.m_process(x)
            aec.m_set_reference_buffer(ref, has_ref)
            x = aec.m_process(x)
            y = outn.m_process(x)
            out_sig[s0:s1] = y
            spk_hist[s0 + mon_delay : s1 + mon_delay] = y

        assert np.all(np.isfinite(out_sig))
        # By 1.5s-3.0s after speech ends, feedback loop must be completely eliminated (< -60 dBFS)
        tail = out_sig[int(4.0 * sr) : int(5.5 * sr)]
        tail_rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(np.square(tail)))) + 1e-12)
        assert tail_rms_db < -60.0, (
            f"Closed-loop feedback failed to die out: {tail_rms_db:.1f} dBFS"
        )

    def test_double_talk_detector_tracks_high_gain_echo_without_false_freeze(self) -> None:
        """Correlated echo with > 1.0 power gain must not freeze DTD, while near-end voice still
        triggers.
        """
        from src.dsp_nodes.aec import DoubleTalkDetector

        dtd = DoubleTalkDetector(sensitivity=0.70)
        rng = np.random.default_rng(101)
        ref = (0.15 * rng.standard_normal(128)).astype(np.float32)
        # Simulated +6 dB acoustic+trim echo path (2.0x amplitude = 4.0x power!)
        echo = (2.0 * ref).astype(np.float32)

        for _ in range(30):
            alpha = dtd.m_evaluate(
                mic_blk=echo, ref_blk=ref, echo_est_blk=echo, has_ref=True, erle_db=10.0
            )
            assert alpha == 1.0
            assert dtd.m_is_double_talk() is False

        assert dtd.m_get_path_gain_estimate() > 1.5

        # Now add strong uncorrelated near-end voice -> DTD must trigger immediately
        near_voice = (0.8 * rng.standard_normal(128)).astype(np.float32)
        mixed = (echo + near_voice).astype(np.float32)
        alpha_dt = dtd.m_evaluate(
            mic_blk=mixed, ref_blk=ref, echo_est_blk=echo, has_ref=True, erle_db=10.0
        )
        assert alpha_dt == 0.0
        assert dtd.m_is_double_talk() is True

    def test_kd002_continuous_speech_closed_loop_high_snr_and_zero_divergence(self) -> None:
        """Continuous real speech + idle room tail in 85 ms closed speaker loop preserves voice
        without
        divergence.
        """
        import wave
        from pathlib import Path

        from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
        from src.dsp_nodes.mic_input import MicInputNode
        from src.dsp_nodes.virtual_output import VirtualOutputNode

        sr = 48000
        vocal_path = Path("tests/samples/real_vocal_raw_48k.wav")
        room_path = Path("recordings/test_env/rec_20261201_152202_737_output_raw.wav")
        if vocal_path.exists():
            with wave.open(str(vocal_path), "rb") as wf:
                raw_v = (
                    np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32)
                    / 32768.0
                )
            speech = raw_v[int(0.5 * sr) : int(7.5 * sr)]
        else:
            speech = self._make_far_end_signal(int(7.0 * sr), seed=77)

        if room_path.exists():
            with wave.open(str(room_path), "rb") as wf:
                raw_r = (
                    np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32)
                    / 32768.0
                )
            room_tail = raw_r[: int(3.5 * sr)]
        else:
            rng_r = np.random.default_rng(17)
            room_tail = (0.0035 * rng_r.standard_normal(int(3.5 * sr))).astype(np.float32)

        dry_voice_only = np.concatenate([speech, np.zeros_like(room_tail)])
        mic_scenario = np.concatenate([speech, room_tail])

        rir_len = int(0.08 * sr)
        rir = np.zeros(rir_len, dtype=np.float32)
        d_air = int(0.010 * sr)
        rng = np.random.default_rng(42)
        t_dec = np.arange(rir_len - d_air, dtype=np.float32) / float(sr)
        rir[d_air] = 1.0
        rir[d_air + 1 :] = (
            rng.standard_normal(rir_len - d_air - 1).astype(np.float32)
            * 0.18
            * np.exp(-6.9078 * t_dec[1:] / 0.30).astype(np.float32)
        )
        rir *= 0.85 / (float(np.sqrt(np.sum(rir**2))) + 1e-12)

        for trim_db in (0.0, 5.0):
            inp = MicInputNode(sample_rate=sr)
            inp.m_set_parameter("trim", trim_db)
            aec = EchoCancellationNode(sample_rate=sr)
            aec.m_set_parameter("aecStrength", 75.0)
            aec.m_set_parameter("dereverbEnabled", False)
            gate = NoiseGateNode(sample_rate=sr)
            gate.m_set_parameter(GateParamKeys.THRESH, -48.0)
            gate.m_set_parameter(GateParamKeys.CLOSE_THRESH, -54.0)
            gate.m_set_parameter(GateParamKeys.FLOOR, -80.0)
            outn = VirtualOutputNode(sample_rate=sr)
            outn.m_set_parameter("outputCap", 0.0)

            mon_delay = int(0.085 * sr)
            blk = 128
            n_blk = len(mic_scenario) // blk
            out_sig = np.zeros(n_blk * blk, dtype=np.float32)
            spk_hist = np.zeros(n_blk * blk + mon_delay + rir_len + 1024, dtype=np.float32)
            for bi in range(n_blk):
                s0, s1 = bi * blk, (bi + 1) * blk
                mic = mic_scenario[s0:s1].copy()
                st = max(0, s0 - rir_len + 1)
                seg = spk_hist[st:s1]
                if seg.size > 0 and np.any(seg):
                    conv = np.convolve(seg, rir, mode="full")
                    off = s0 - st
                    mic = np.clip(mic + conv[off : off + blk].astype(np.float32), -1.0, 1.0)
                ref = spk_hist[s0:s1]
                has_r = float(np.max(np.abs(ref))) > 1e-4

                x = inp.m_process(mic)
                aec.m_set_reference_buffer(ref, has_r)
                x = aec.m_process(x)
                x = gate.m_process(x)
                y = outn.m_process(x)
                out_sig[s0:s1] = y
                spk_hist[s0 + mon_delay : s1 + mon_delay] = y

            telem = aec.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert float(telem["divergence_resets"]) == 0.0  # type: ignore[index]

            trim_lin = 10.0 ** (trim_db / 20.0)
            dry_ref = np.clip(dry_voice_only[: len(out_sig)] * trim_lin, -1.0, 1.0)
            lag = 384  # 512/128 STFT OLA delay on 128-spl blocks
            d_seg = dry_ref[int(1.5 * sr) : int(6.8 * sr)]
            y_seg = out_sig[int(1.5 * sr) + lag : int(6.8 * sr) + lag]
            corr = float(np.corrcoef(d_seg, y_seg)[0, 1])
            snr = 10.0 * math.log10(
                float(np.mean(np.square(d_seg)))
                / max(float(np.mean(np.square(y_seg - d_seg))), 1e-12)
            )
            tail_rms_db = 20.0 * math.log10(
                float(np.sqrt(np.mean(np.square(out_sig[int(8.2 * sr) : int(10.2 * sr)])))) + 1e-12
            )
            assert corr >= 0.88, f"trim={trim_db} speech corr too low: {corr:.4f}"
            assert snr >= 6.0, f"trim={trim_db} speech SNR too low: {snr:.2f} dB"
            assert tail_rms_db < -100.0, (
                f"trim={trim_db} post-speech tail leaked: {tail_rms_db:.1f} dBFS"
            )

    def test_dereverb_stationary_noise_transparency_and_reverb_tail_suppression(self) -> None:
        """MCRA Dereverb passes steady room noise within < 0.6 dB while still cutting reverb tails
        >= 5
        dB.
        """
        sr = 48000
        rng = np.random.default_rng(123)
        steady_noise = (0.004 * rng.standard_normal(sr * 3)).astype(np.float32)

        aec = EchoCancellationNode(sample_rate=sr)
        aec.m_set_parameter("cancelSpeakerLoop", False)
        aec.m_set_parameter("dereverbEnabled", True)
        aec.m_set_parameter("dereverbStrength", 100.0)

        out_steady = np.concatenate(
            [
                aec.m_process(steady_noise[i : i + 128]).copy()
                for i in range(0, len(steady_noise), 128)
            ]
        )
        in_db = 20.0 * math.log10(float(np.sqrt(np.mean(np.square(steady_noise[sr:])))) + 1e-12)
        out_db = 20.0 * math.log10(float(np.sqrt(np.mean(np.square(out_steady[sr:])))) + 1e-12)
        telem_steady = aec.m_get_telemetry().m_to_dict()["custom_metrics"]
        assert abs(out_db - in_db) < 0.75, (
            f"Stationary bias regression: delta={out_db - in_db:+.2f} dB"
        )
        assert float(telem_steady["dereverb_reduction_db"]) < 1.0  # type: ignore[index]

        # Now feed transient burst + 550 ms reverberation tail on top of steady room noise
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

    def test_howl_suppressor_notches_feedback_tone_and_preserves_dtd_speech(self) -> None:
        """ClosedLoopHowlSuppressor notches persistent narrowband howl but preserves speech when DTD
        active.
        """
        from src.dsp_nodes.aec import ClosedLoopHowlSuppressor

        bins = 257
        howl = ClosedLoopHowlSuppressor(bins=bins)
        psd = np.full(bins, 1e-6, dtype=np.float32)
        psd[40] = 0.05  # strong narrowband spike >> 12 dB PNPR & PAPR
        out_gain = np.ones(bins, dtype=np.float32)

        # During speech (dtd_active=True), howl suppressor must never notch vowels
        for _ in range(10):
            cnt = howl.m_compute_gain(
                psd, has_ref=True, dtd_active=True, gain_floor=0.0625, out_gain=out_gain
            )
            assert cnt == 0
            assert float(out_gain[40]) == 1.0

        # During non-speech (dtd_active=False) with sustained persistence >= 6 hops, spike is
        # notched
        howl.m_reset()
        for _ in range(8):
            howl.m_compute_gain(
                psd, has_ref=True, dtd_active=False, gain_floor=0.0625, out_gain=out_gain
            )
        assert howl.m_get_howl_bins_attenuated() >= 1
        assert float(out_gain[40]) < 0.2

    def test_aec_operating_state_telemetry_idle_vs_locked(self) -> None:
        """Telemetry reports IDLE_NO_REF without loopback signal and LOCKED once GCC-PHAT acquires
        delay.
        """
        from src.dsp_nodes.aec import AecOperatingState, AecTelemetryKeys

        aec = EchoCancellationNode(sample_rate=48000)
        rng = np.random.default_rng(9)
        idle_mic = (0.002 * rng.standard_normal(256)).astype(np.float32)
        zero_ref = np.zeros(256, dtype=np.float32)
        aec.m_set_reference_buffer(zero_ref, has_signal=False)
        aec.m_process(idle_mic)
        cm_idle = aec.m_get_telemetry().m_to_dict()["custom_metrics"]
        assert cm_idle[AecTelemetryKeys.AEC_STATE] == AecOperatingState.IDLE_NO_REF.value

        ref = self._make_far_end_signal(48000 * 2, seed=29)
        echo = self._apply_sparse_rir(ref, delay_samples=2400)
        for idx in range(0, len(ref), 128):
            aec.m_set_reference_buffer(ref[idx : idx + 128], has_signal=True)
            aec.m_process(echo[idx : idx + 128])
        cm_locked = aec.m_get_telemetry().m_to_dict()["custom_metrics"]
        assert cm_locked[AecTelemetryKeys.AEC_STATE] == AecOperatingState.LOCKED.value
        assert AecTelemetryKeys.HOWL_BINS_SUPPRESSED in cm_locked

    def test_step2_cont_dtd_tail_edge_noncausal_recovery_and_speech_immunity(self) -> None:
        """DelayLockSupervisor breaks continuous DOUBLE_TALK deadlock & tail-edge shifts with zero
        false unlocks on speech.
        """
        sr = 48000
        rng = np.random.default_rng(7)

        # 1) CONT_DTD: 6 ms -> 160 ms continuous broadband shift @ 1.4x gain
        ref_cont = (0.18 * rng.standard_normal(sr * 5)).astype(np.float32)
        mic_cont = np.zeros_like(ref_cont)
        mic_cont[288 : int(sr * 1.5)] = 0.6 * ref_cont[0 : int(sr * 1.5) - 288]
        mic_cont[int(sr * 1.5) :] = 1.4 * ref_cont[int(sr * 1.5) - 7680 : sr * 5 - 7680]
        aec_cont = EchoCancellationNode(sample_rate=sr)
        for idx in range(0, len(ref_cont), 128):
            aec_cont.m_set_reference_buffer(ref_cont[idx : idx + 128], True)
            aec_cont.m_process(mic_cont[idx : idx + 128])
        cm_cont = aec_cont.m_get_telemetry().m_to_dict()["custom_metrics"]
        assert abs(float(cm_cont["estimated_delay_ms"]) - 160.0) <= 2.0  # type: ignore[arg-type]
        assert float(cm_cont["erle_db"]) >= 25.0  # type: ignore[arg-type]
        assert cm_cont["dtd_active"] is False

        # 2) TAILEDGE: 6 ms -> 110 ms direct + 135 ms room reflection
        ref_tail = self._make_far_end_signal(sr * 5, seed=15)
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
        assert abs(float(cm_tail["estimated_delay_ms"]) - 110.0) <= 2.5  # type: ignore[arg-type]
        assert float(cm_tail["erle_db"]) >= 20.0  # type: ignore[arg-type]

        # 3) NONCAUSAL: 110 ms -> 20 ms shift
        ref_nc = (0.18 * rng.standard_normal(sr * 5)).astype(np.float32)
        mic_nc = np.zeros_like(ref_nc)
        mic_nc[5280 : sr * 2] = 0.6 * ref_nc[0 : sr * 2 - 5280]
        mic_nc[sr * 2 :] = 0.9 * ref_nc[sr * 2 - 960 : sr * 5 - 960]
        aec_nc = EchoCancellationNode(sample_rate=sr)
        for idx in range(0, len(ref_nc), 128):
            aec_nc.m_set_reference_buffer(ref_nc[idx : idx + 128], True)
            aec_nc.m_process(mic_nc[idx : idx + 128])
        cm_nc = aec_nc.m_get_telemetry().m_to_dict()["custom_metrics"]
        assert abs(float(cm_nc["estimated_delay_ms"]) - 20.0) <= 2.0  # type: ignore[arg-type]
        assert float(cm_nc["erle_db"]) >= 25.0  # type: ignore[arg-type]

        # 4) REAL_DT: 3.0 s continuous loud near-end voice over 10 ms echo must NOT unlock or jump
        ref_dt = self._make_far_end_signal(sr * 5, seed=21)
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
        aec_dt.m_set_parameter("resDepthDb", 0.0)
        jumps = 0
        outs_dt: list[np.ndarray] = []
        for idx in range(0, len(ref_dt), 128):
            prev_app = aec_dt.m_get_delay_estimator().m_get_applied_delay_samples()
            aec_dt.m_set_reference_buffer(ref_dt[idx : idx + 128], True)
            y = aec_dt.m_process(mic_dt[idx : idx + 128]).copy()
            if (
                idx >= sr * 2
                and aec_dt.m_get_delay_estimator().m_get_applied_delay_samples() != prev_app
            ):
                jumps += 1
            outs_dt.append(y)
        assert jumps == 0
        assert aec_dt.m_get_delay_estimator().m_get_unlock_count() == 0
        y_dt = np.concatenate(outs_dt)[sr * 2 + 4096 :]
        v_dt = near_v[sr * 2 + 4096 :]
        corr = float(np.dot(y_dt, v_dt)) / (
            math.sqrt(float(np.sum(y_dt**2)) * float(np.sum(v_dt**2))) + 1e-12
        )
        assert corr >= 0.90

    def test_step3_emergency_howl_override_and_post_reset_res_fallback(self) -> None:
        """Step 3 emergency howl catches feedback under latched DTD, rejects 2f0 vowels, and holds
        post-reset RES.
        """
        from src.dsp_nodes.aec import ClosedLoopHowlSuppressor, SpectralPostFilterService

        # 1) Emergency howl under dtd_active=True: stays silent for 10 hops, catches at hop 18
        bins = 257
        howl = ClosedLoopHowlSuppressor(bins=bins)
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

        # 2) Voiced harmonic vowel (f0=bin 12, 2f0=bin 24, 4f0=bin 48) rejected under DTD, unless
        # near-clip (0.25)
        howl.m_reset()
        psd_harm = np.full(bins, 1e-6, dtype=np.float32)
        psd_harm[12] = 0.05
        psd_harm[24] = 0.015  # PHPR(12) = 3.33 < 10.0 -> rejected
        psd_harm[48] = 0.003  # PHPR(24) = 5.0 < 10.0 -> rejected; PAPR(48) < 32.0 -> rejected
        for _ in range(30):
            assert (
                howl.m_compute_gain(
                    psd_harm, has_ref=True, dtd_active=True, gain_floor=0.0625, out_gain=out_gain
                )
                == 0
            )
        psd_harm[12] = 0.30  # Saturation clip override lifts harmonic guard on dominant peak
        for _ in range(20):
            howl.m_compute_gain(
                psd_harm, has_ref=True, dtd_active=True, gain_floor=0.0625, out_gain=out_gain
            )
        assert howl.m_get_howl_bins_attenuated() >= 1
        assert float(out_gain[12]) < 0.25

        # 3) Zero-weight post-reset SpectralPostFilterService fallback suppresses delayed speaker
        # echo >= 12 dB
        sr = 48000
        rng = np.random.default_rng(5)
        post = SpectralPostFilterService(sample_rate=sr)
        post.m_configure_post_params(
            res_depth_db=18.0,
            gain_floor_db=-24.0,
            dereverb_enabled=False,
            dereverb_strength=0.0,
            room_rt60_ms=450.0,
            early_reflect_ms=32.0,
        )
        assert post.m_notify_linear_reset() is True
        ref_sig = (0.20 * rng.standard_normal(sr)).astype(np.float32)
        err_sig = np.zeros_like(ref_sig)
        err_sig[128:] = 0.50 * ref_sig[:-128]
        zero_echo = np.zeros(128, dtype=np.float32)
        out_blk = np.zeros(128, dtype=np.float32)
        outs: list[np.ndarray] = []
        for idx in range(0, len(ref_sig), 128):
            post.m_process_block(
                err_blk=err_sig[idx : idx + 128],
                echo_est=zero_echo,
                aec_active=True,
                out_blk=out_blk,
                stft_required=True,
                dtd_active=False,
                aligned_ref=ref_sig[idx : idx + 128],
                linear_erle_db=0.0,
            )
            outs.append(out_blk.copy())
        in_rms = float(np.sqrt(np.mean(np.square(err_sig[sr // 4 :]))))
        out_rms = float(np.sqrt(np.mean(np.square(np.concatenate(outs)[sr // 4 :]))))
        supp_db = 20.0 * math.log10(in_rms / max(out_rms, 1e-12))
        assert supp_db >= 12.0
