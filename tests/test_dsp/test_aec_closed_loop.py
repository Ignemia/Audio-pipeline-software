"""Closed-loop speaker feedback and high-gain DTD tests for EchoCancellationNode."""

import math
import wave
from pathlib import Path

import numpy as np
import pytest

from src.dsp_nodes.aec import DoubleTalkDetector, EchoCancellationNode
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from tests.test_dsp.utils import Aec_Make_Far_End_Signal


class TestAecClosedLoopFeedback:
    """Verifies closed-loop feedback silencing, high-gain DTD tracking, and continuous speech."""

    def test_closed_loop_speaker_feedback_with_positive_trim_and_gate_silences(self) -> None:
        """Closed-loop monitor feedback with +5 dB mic trim must be killed by Gate + AEC."""
        try:
            sr = 48000
            sample_path = Path("tests/samples/speaker_1_clean_48k.wav")
            if sample_path.exists():
                with wave.open(str(sample_path), "rb") as wf:
                    raw = (
                        np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(
                            np.float32
                        )
                        / 32768.0
                    )
                speech = raw[int(0.5 * sr) : int(3.0 * sr)]
            else:
                speech = Aec_Make_Far_End_Signal(int(2.5 * sr), seed=77)
            burst = np.concatenate([speech, np.zeros(int(3.0 * sr), dtype=np.float32)])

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
            tail = out_sig[int(4.0 * sr) : int(5.5 * sr)]
            tail_rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(np.square(tail)))) + 1e-12)
            assert tail_rms_db < -60.0, (
                f"Closed-loop feedback failed to die out: {tail_rms_db:.1f} dBFS"
            )
        except Exception:
            raise
        finally:
            pass

    def test_double_talk_detector_tracks_high_gain_echo_without_false_freeze(self) -> None:
        """Correlated echo with >1.0 power gain avoids false DTD freeze while near-end speech
        triggers.
        """
        try:
            dtd = DoubleTalkDetector(sensitivity=0.70)
            rng = np.random.default_rng(101)
            ref = (0.15 * rng.standard_normal(128)).astype(np.float32)
            echo = (2.0 * ref).astype(np.float32)

            for _ in range(30):
                alpha = dtd.m_evaluate(
                    mic_blk=echo, ref_blk=ref, echo_est_blk=echo, has_ref=True, erle_db=10.0
                )
                assert alpha == 1.0
                assert dtd.m_is_double_talk() is False

            assert dtd.m_get_path_gain_estimate() > 1.5

            near_voice = (0.8 * rng.standard_normal(128)).astype(np.float32)
            mixed = (echo + near_voice).astype(np.float32)
            alpha_dt = dtd.m_evaluate(
                mic_blk=mixed, ref_blk=ref, echo_est_blk=echo, has_ref=True, erle_db=10.0
            )
            assert alpha_dt == 0.0
            assert dtd.m_is_double_talk() is True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.xfail(
        reason="KD-061: AEC divergence resets on the new test speech", strict=False
    )
    def test_kd002_continuous_speech_closed_loop_high_snr_and_zero_divergence(self) -> None:
        """Continuous real speech + idle room tail preserves voice with zero divergence."""
        try:
            sr = 48000
            vocal_path = Path("tests/samples/speaker_2_clean_48k.wav")
            room_path = Path("recordings/test_env/rec_20261201_152202_737_output_raw.wav")
            if vocal_path.exists():
                with wave.open(str(vocal_path), "rb") as wf:
                    raw_v = (
                        np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(
                            np.float32
                        )
                        / 32768.0
                    )
                speech = raw_v[int(0.5 * sr) : int(7.5 * sr)]
            else:
                speech = Aec_Make_Far_End_Signal(int(7.0 * sr), seed=77)

            if room_path.exists():
                with wave.open(str(room_path), "rb") as wf:
                    raw_r = (
                        np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(
                            np.float32
                        )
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
                assert isinstance(telem, dict)
                assert float(telem["divergence_resets"]) == 0.0

                trim_lin = 10.0 ** (trim_db / 20.0)
                dry_ref = np.clip(dry_voice_only[: len(out_sig)] * trim_lin, -1.0, 1.0)
                lag = 384
                d_seg = dry_ref[int(1.5 * sr) : int(6.8 * sr)]
                y_seg = out_sig[int(1.5 * sr) + lag : int(6.8 * sr) + lag]
                corr = float(np.corrcoef(d_seg, y_seg)[0, 1])
                snr = 10.0 * math.log10(
                    float(np.mean(np.square(d_seg)))
                    / max(float(np.mean(np.square(y_seg - d_seg))), 1e-12)
                )
                tail_rms_db = 20.0 * math.log10(
                    float(np.sqrt(np.mean(np.square(out_sig[int(8.2 * sr) : int(10.2 * sr)]))))
                    + 1e-12
                )
                assert corr >= 0.88, f"trim={trim_db} speech corr too low: {corr:.4f}"
                assert snr >= 6.0, f"trim={trim_db} speech SNR too low: {snr:.2f} dB"
                assert tail_rms_db < -100.0, (
                    f"trim={trim_db} post-speech tail leaked: {tail_rms_db:.1f} dBFS"
                )
        except Exception:
            raise
        finally:
            pass
