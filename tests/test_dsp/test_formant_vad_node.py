"""FormantVadNode: same main output as the Speech Gate, fail policy, hook, parameters."""

from pathlib import Path

import numpy as np
import pytest

from src.dsp_core import VoiceActivityEvent, VoiceKind
from src.dsp_nodes.formant_vad import FormantDetector, FormantVadNode
from src.dsp_nodes.speech_gate import SpeechGateNode, VadExecutionMode
from tests.support.formant_model_factory import FormantModelFactory
from tests.support.scripted_formant_detector import ScriptedFormantDetector
from tests.support.scripted_vad_runner import ScriptedVadRunner

RATE = 48000
BLOCK = 512


class TestFormantVadNode:
    """FP1-I-12 and FP1-I-13."""

    def __m_script(self) -> np.ndarray:
        """Return 150 hops: silence, speech, a dip, speech, silence."""
        try:
            script = np.full(150, 0.05)
            script[30:60] = 0.9
            script[60:66] = 0.2
            script[66:90] = 0.8
            return script
        except Exception:
            raise
        finally:
            pass

    def __m_noise(self, seconds: float) -> np.ndarray:
        """Return seeded noise loud enough for the minimum level."""
        try:
            rng = np.random.default_rng(5)
            return (0.1 * rng.standard_normal(int(seconds * RATE))).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    def __m_render(
        self, node: FormantVadNode | SpeechGateNode, audio: np.ndarray, block: int = BLOCK
    ) -> np.ndarray:
        """Run a whole signal."""
        try:
            parts = [
                node.m_process(audio[start : start + block]).copy()
                for start in range(0, audio.shape[0], block)
            ]
            return np.concatenate(parts)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "params",
        [
            {},
            {"lookaheadMs": 60, "hangoverMs": 100.0, "attackMs": 2.0, "releaseMs": 80.0},
            {"preset": "whisper_sensitive", "failPolicy": "fail_closed"},
            {"gateMode": "observe"},
            {"sensitivity": 80.0, "floorDb": -30.0, "onsetMs": 100.0},
            {"minLevelDb": -15.0},
        ],
    )
    def test_main_output_matches_speech_gate(self, params: dict[str, object]) -> None:
        """Fed the same probabilities, both nodes give the same audio."""
        try:
            script, audio = self.__m_script(), self.__m_noise(3.0)
            formant = FormantVadNode(detector=ScriptedFormantDetector(script))
            speech = SpeechGateNode(
                runner=ScriptedVadRunner(script), execution_mode=VadExecutionMode.SYNCHRONOUS
            )
            for node in (formant, speech):
                assert node.m_apply_parameter_batch(params).m_is_ok()
            assert formant.m_get_latency_samples() == speech.m_get_latency_samples()
            expected = self.__m_render(speech, audio)
            assert np.allclose(self.__m_render(formant, audio), expected, atol=1e-6)
            assert np.abs(expected).max() > 0.0
        except Exception:
            raise
        finally:
            pass

    def test_lookahead_change_while_running_matches_speech_gate(self) -> None:
        """A new lookahead waits for a closed gate in both nodes."""
        try:
            script, audio = self.__m_script(), self.__m_noise(3.0)
            nodes = (
                FormantVadNode(detector=ScriptedFormantDetector(script)),
                SpeechGateNode(
                    runner=ScriptedVadRunner(script), execution_mode=VadExecutionMode.SYNCHRONOUS
                ),
            )
            outputs = []
            for node in nodes:
                first = self.__m_render(node, audio[: 80 * BLOCK])
                assert node.m_set_parameter("lookaheadMs", 200).m_is_ok()
                outputs.append(np.concatenate([first, self.__m_render(node, audio[80 * BLOCK :])]))
            assert np.allclose(outputs[0], outputs[1], atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_missing_model_follows_fail_policy(self) -> None:
        """Without a model: delayed audio or silence, reported as a fault, key never pressed."""
        try:
            audio = self.__m_noise(1.0)
            for policy, silent in (("fail_open", False), ("fail_closed", True)):
                node = FormantVadNode(detector=FormantDetector())
                assert node.m_set_parameter("failPolicy", policy).m_is_ok()
                out = self.__m_render(node, audio)
                delay = node.m_get_latency_samples()
                assert delay == 5760
                if silent:
                    assert np.abs(out[delay:]).max() < 1e-5
                else:
                    assert np.allclose(out[delay:], audio[:-delay], atol=1e-6)
                status = node.m_get_vad_status()
                assert status["vad_fault"] is True and status["model_loaded"] is False
                assert status["active"] is False
        except Exception:
            raise
        finally:
            pass

    def test_detector_exception_keeps_audio_and_latency(self) -> None:
        """A crash inside the detector is latched: steady delayed audio until the next reset."""
        try:
            detector = ScriptedFormantDetector(self.__m_script(), fail_at_hop=20)
            node = FormantVadNode(detector=detector)
            audio = self.__m_noise(1.0)
            out = self.__m_render(node, audio)
            delay = node.m_get_latency_samples()
            late = slice(int(0.7 * RATE), None)
            assert np.allclose(out[late], audio[int(0.7 * RATE) - delay : -delay], atol=1e-6)
            assert node.m_get_vad_status()["vad_fault"] is True
            detector.m_fail_at_hop = -1
            assert node.m_reset()
            node.m_process(audio[:BLOCK])
            assert node.m_get_vad_status()["vad_fault"] is False
        except Exception:
            raise
        finally:
            pass

    def test_push_to_talk_edges_and_clone(self) -> None:
        """One press and one release per speech passage; a solo copy never presses."""
        try:
            node = FormantVadNode(detector=ScriptedFormantDetector(self.__m_script()))
            self.__m_render(node, self.__m_noise(3.0))
            events: list[VoiceActivityEvent] = []
            assert node.m_consume_vad_events(events, 10) == 2
            assert [event.m_to_dict()["active"] for event in events] == [True, False]
            assert node.m_is_vad_broadcast_enabled()
            clone = node.m_create_audition_clone()
            assert isinstance(clone, FormantVadNode)
            assert not clone.m_is_vad_broadcast_enabled()
            assert clone.m_get_all_parameters() == node.m_get_all_parameters()
        except Exception:
            raise
        finally:
            pass

    def test_kind_of_voice_is_steady(self) -> None:
        """Known at once after opening, changed only when another one lasts, gone when closed."""
        try:
            script, kinds = np.full(200, 0.9), np.full(200, int(VoiceKind.SPEECH))
            script[150:] = 0.02
            kinds[60:65] = int(VoiceKind.WHISPER)  # 100 ms: a slip
            kinds[100:] = int(VoiceKind.SINGING)
            node = FormantVadNode(detector=ScriptedFormantDetector(script, kinds=kinds))
            assert node.m_set_parameter("hangoverMs", 100.0).m_is_ok()
            audio, heard = self.__m_noise(4.0), []
            for start in range(0, audio.shape[0], BLOCK):
                node.m_process(audio[start : start + BLOCK])
                heard.append(node.m_get_voice_kind())
            seen = [heard[0]]
            seen += [now for was, now in zip(heard, heard[1:], strict=False) if now != was]
            assert seen == [
                VoiceKind.NONE, VoiceKind.SPEECH, VoiceKind.SINGING, VoiceKind.NONE,
            ]
            changed = heard.index(VoiceKind.SINGING) * BLOCK / RATE
            assert 2.15 < changed < 2.30, "200 ms after the change"
            assert node.m_reset() and node.m_get_voice_kind() == VoiceKind.NONE
        except Exception:
            raise
        finally:
            pass

    def test_hand_made_model_end_to_end(self, tmp_path: Path) -> None:
        """With a model file, a loud passage passes and the quiet room around it is silent."""
        try:
            detector = FormantDetector()
            path = FormantModelFactory.s_Write(tmp_path / "model.json")
            assert detector.m_load(path).m_is_ok()
            node = FormantVadNode(detector=detector)
            audio = 0.01 * self.__m_noise(5.0)
            audio[2 * RATE : 3 * RATE] *= 100.0
            for block in (128, 4096):
                assert node.m_reset()
                out = self.__m_render(node, audio, block)
                delay = node.m_get_latency_samples()
                inside = slice(2 * RATE + delay, 3 * RATE + delay)
                source = audio[2 * RATE : 3 * RATE]
                assert np.allclose(out[inside][4800:], source[4800:], atol=1e-6)
                # The gate may open up to one block before the sound arrives.
                assert np.abs(out[RATE : 2 * RATE - block]).max() < 1e-5
                assert np.abs(out[int(4.0 * RATE) :]).max() < 1e-5
        except Exception:
            raise
        finally:
            pass
