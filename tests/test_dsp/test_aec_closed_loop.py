"""Closed-loop speaker feedback and high-gain DTD tests for EchoCancellationNode."""

import math
from functools import cache, partial

import numpy as np
import pytest

from src.dsp_nodes.aec import AecParamKeys, DoubleTalkDetector, EchoCancellationNode
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from tests.support.sample_audio import SampleAudio
from tests.test_dsp.utils import (
    VOICE_TOLERANCE_DB,
    Aec_Run_Speaker_Loop,
    Dsp_Set_Node_Params,
    Dsp_Voice_Gain_Db,
)


class TestAecClosedLoopFeedback:
    """Verifies closed-loop feedback silencing, high-gain DTD tracking, and continuous speech."""

    RATE: int = 48000

    @staticmethod
    def c_AecThenGate(
        inp: MicInputNode,
        aec: EchoCancellationNode,
        gate: NoiseGateNode,
        outn: VirtualOutputNode,
        mic: np.ndarray,
        ref: np.ndarray,
        has_ref: bool,
    ) -> np.ndarray:
        """Run one block through mic input, echo canceller, gate and output."""
        try:
            x = inp.m_process(mic)
            aec.m_set_reference_buffer(ref, has_ref)
            x = aec.m_process(x)
            x = gate.m_process(x)
            return outn.m_process(x)
        except Exception:
            raise
        finally:
            pass

    def test_closed_loop_speaker_feedback_with_positive_trim_and_gate_silences(self) -> None:
        """Closed-loop monitor feedback with +5 dB mic trim must be killed by Gate + AEC."""
        try:
            sr = 48000
            speech = SampleAudio.s_Named("speaker_1_clean", 3.0)[int(0.5 * sr) :]
            burst = np.concatenate([speech, np.zeros(int(3.0 * sr), dtype=np.float32)])

            inp = MicInputNode(sample_rate=sr)
            Dsp_Set_Node_Params(inp, {IoNodeParamKeys.TRIM: 5.0})
            gate = NoiseGateNode(sample_rate=sr)
            Dsp_Set_Node_Params(
                gate,
                {
                    GateParamKeys.THRESH: -40.0,
                    GateParamKeys.CLOSE_THRESH: -48.0,
                },
            )
            aec = EchoCancellationNode(sample_rate=sr)
            Dsp_Set_Node_Params(
                aec,
                {
                    AecParamKeys.AEC_STRENGTH: 75.0,
                    AecParamKeys.DEREVERB_ENABLED: False,
                },
            )
            outn = VirtualOutputNode(sample_rate=sr)
            Dsp_Set_Node_Params(outn, {IoNodeParamKeys.OUTPUT_CAP: 0.0})

            def process_block(mic: np.ndarray, ref: np.ndarray, has_ref: bool) -> np.ndarray:
                """Mic input, gate, echo canceller, output."""
                x = inp.m_process(mic)
                x = gate.m_process(x)
                aec.m_set_reference_buffer(ref, has_ref)
                x = aec.m_process(x)
                return outn.m_process(x)

            out_sig = Aec_Run_Speaker_Loop(burst, sr, 256, process_block)

            assert np.all(np.isfinite(out_sig))
            tail = out_sig[int(4.0 * sr) : int(5.5 * sr)]
            tail_rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(np.square(tail)))) + 1e-12)
            assert tail_rms_db < -60.0, (
                f"Closed-loop feedback failed to die out: {tail_rms_db:.1f} dBFS"
            )
            trimmed = speech * 10.0 ** (5.0 / 20.0)
            level = Dsp_Voice_Gain_Db(out_sig, trimmed, aec.m_get_latency_samples(), sr // 2)
            assert -2.0 * VOICE_TOLERANCE_DB <= level <= VOICE_TOLERANCE_DB, level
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
                detected = dtd.m_evaluate(echo, ref, echo, has_ref=True)
                assert detected is False
                assert dtd.m_is_double_talk() is False

            assert dtd.m_get_path_gain_estimate() > 1.5

            near_voice = (0.8 * rng.standard_normal(128)).astype(np.float32)
            mixed = (echo + near_voice).astype(np.float32)
            detected = dtd.m_evaluate(mixed, ref, echo, has_ref=True)
            assert detected is True
            assert dtd.m_is_double_talk() is True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    @cache
    def c_SpeakInLoop(
        trim_db: float, speaker: str = "speaker_2_clean"
    ) -> tuple[np.ndarray, np.ndarray, int, float]:
        """Speak for 7 s beside open speakers, then leave 3.5 s of room noise.

        Return the output, the voice at the level it should have, the reported delay of the
        canceller and how often it had to start over. Each case runs once for all checks.
        """
        try:
            sr = TestAecClosedLoopFeedback.RATE
            speech = SampleAudio.s_Named(speaker, 7.5)[int(0.5 * sr) :]
            rng_r = np.random.default_rng(17)
            room_tail = (0.0035 * rng_r.standard_normal(int(3.5 * sr))).astype(np.float32)

            inp = MicInputNode(sample_rate=sr)
            Dsp_Set_Node_Params(inp, {IoNodeParamKeys.TRIM: trim_db})
            aec = EchoCancellationNode(sample_rate=sr)
            Dsp_Set_Node_Params(
                aec,
                {
                    AecParamKeys.AEC_STRENGTH: 75.0,
                    AecParamKeys.DEREVERB_ENABLED: False,
                },
            )
            gate = NoiseGateNode(sample_rate=sr)
            Dsp_Set_Node_Params(
                gate,
                {
                    GateParamKeys.THRESH: -48.0,
                    GateParamKeys.CLOSE_THRESH: -54.0,
                    GateParamKeys.FLOOR: -80.0,
                },
            )
            outn = VirtualOutputNode(sample_rate=sr)
            Dsp_Set_Node_Params(outn, {IoNodeParamKeys.OUTPUT_CAP: 0.0})

            process_block = partial(
                TestAecClosedLoopFeedback.c_AecThenGate, inp, aec, gate, outn
            )
            out_sig = Aec_Run_Speaker_Loop(
                np.concatenate([speech, room_tail]), sr, 128, process_block
            )
            telem = aec.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert isinstance(telem, dict)
            dry_voice = np.concatenate([speech, np.zeros_like(room_tail)])[: len(out_sig)]
            wanted = np.clip(dry_voice * 10.0 ** (trim_db / 20.0), -1.0, 1.0)
            resets = float(telem["divergence_resets"])
            return out_sig, wanted, aec.m_get_latency_samples(), resets
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("trim_db", "speaker"),
        [
            (0.0, "speaker_2_clean"),
            (5.0, "speaker_2_clean"),
            pytest.param(
                0.0,
                "speaker_3_clean",
                marks=pytest.mark.xfail(
                    reason="KD-061: the filter learns from this voice and is reset once",
                    strict=True,
                    raises=AssertionError,
                ),
            ),
        ],
    )
    def test_continuous_speech_never_makes_the_canceller_start_over(
        self, trim_db: float, speaker: str
    ) -> None:
        """What it learned about the room is kept while somebody speaks."""
        try:
            resets = self.c_SpeakInLoop(trim_db, speaker)[3]
            assert resets == 0.0, resets
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("trim_db", [0.0, 5.0])
    def test_continuous_speech_stays_loud_and_the_loop_falls_silent(self, trim_db: float) -> None:
        """The voice keeps its level; after it nothing goes round the loop any more."""
        try:
            sr = self.RATE
            out_sig, wanted, lag, _resets = self.c_SpeakInLoop(trim_db)
            assert np.all(np.isfinite(out_sig))
            level = Dsp_Voice_Gain_Db(
                out_sig[: int(6.8 * sr) + lag], wanted[: int(6.8 * sr)], lag, int(1.5 * sr)
            )
            assert -2.0 * VOICE_TOLERANCE_DB <= level <= VOICE_TOLERANCE_DB, level
            # The speech ends at 7 s; the gate needs about 1.5 s to fade down to its floor.
            tail = out_sig[int(9.0 * sr) : int(10.2 * sr)]
            tail_rms_db = 20.0 * math.log10(float(np.sqrt(np.mean(np.square(tail)))) + 1e-12)
            assert tail_rms_db < -100.0, f"post-speech tail leaked: {tail_rms_db:.1f} dBFS"
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("trim_db", "speaker"),
        [
            (0.0, "speaker_2_clean"),
            (5.0, "speaker_2_clean"),
            pytest.param(
                5.0,
                "speaker_3_clean",
                marks=pytest.mark.xfail(
                    reason="KD-061: with +5 dB trim the echo colours the voice too much",
                    strict=True,
                    raises=AssertionError,
                ),
            ),
        ],
    )
    def test_kd002_continuous_speech_stays_clean_in_the_loop(
        self, trim_db: float, speaker: str
    ) -> None:
        """The voice in the output is close to the voice alone: hardly any echo is left in it."""
        try:
            sr = self.RATE
            out_sig, wanted, lag, _resets = self.c_SpeakInLoop(trim_db, speaker)
            d_seg = wanted[int(1.5 * sr) : int(6.8 * sr)]
            y_seg = out_sig[int(1.5 * sr) + lag : int(6.8 * sr) + lag]
            corr = float(np.corrcoef(d_seg, y_seg)[0, 1])
            snr = 10.0 * math.log10(
                float(np.mean(np.square(d_seg)))
                / max(float(np.mean(np.square(y_seg - d_seg))), 1e-12)
            )
            assert corr >= 0.88, f"speech corr too low: {corr:.4f}"
            assert snr >= 6.0, f"speech SNR too low: {snr:.2f} dB"
        except Exception:
            raise
        finally:
            pass
