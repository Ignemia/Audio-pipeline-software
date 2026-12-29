"""A switch of the gate's detector goes on from the sound of now, not from an old level."""

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode, TelemetryKeys
from src.dsp_math import DspUnitConverter, LevelDetectMode
from src.dsp_nodes.gate import GateParamKeys, GateState, GateTelemetryKeys, NoiseGateNode
from tests.support.sample_audio import SampleAudio
from tests.test_dsp.utils import Dsp_Set_Node_Params

SAMPLE_RATE = 48000
BLOCK = 480
SPEECH = "speaker_1_clean"
SPEECH_S = 3.0
NOISE_S = 5
NOISE_DBFS = -70.0


class TestGateDetectorSwitch:
    """Both ways between the detectors RMS and Peak, with quiet noise in the room."""

    def __m_run(self, node: NoiseGateNode, sound: np.ndarray) -> list[GateState]:
        """Send the sound through the gate and return its state after each block."""
        try:
            states: list[GateState] = []
            for start in range(0, sound.shape[0] - BLOCK + 1, BLOCK):
                node.m_process(sound[start : start + BLOCK])
                states.append(node.m_get_gate_state())
            return states
        except Exception:
            raise
        finally:
            pass

    def __m_noise(self, seconds: int, seed: int) -> np.ndarray:
        """Return steady noise as quiet as a room."""
        try:
            noise = np.random.default_rng(seed).standard_normal(seconds * SAMPLE_RATE)
            return (noise * DspUnitConverter.s_DbToLinear(NOISE_DBFS)).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("to_basic", [False, True])
    def test_back_to_rms_does_not_open_on_speech_of_long_ago(self, to_basic: bool) -> None:
        """Speech in RMS, 5 s of quiet noise in Peak, then RMS again: the gate stays closed."""
        try:
            node = NoiseGateNode(sample_rate=SAMPLE_RATE)
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            speech = SampleAudio.s_Named(SPEECH, SPEECH_S).astype(np.float32)
            loudest = max(
                range(0, speech.shape[0] - BLOCK, BLOCK),
                key=lambda start: float(np.max(np.abs(speech[start : start + BLOCK]))),
            )
            states = self.__m_run(node, speech[: loudest + BLOCK])
            assert states[-1] == GateState.OPEN
            Dsp_Set_Node_Params(node, {GateParamKeys.DETECT_MODE: LevelDetectMode.PEAK.value})
            assert self.__m_run(node, self.__m_noise(NOISE_S, 1))[-1] == GateState.CLOSED
            if to_basic:
                assert node.m_set_config_mode(NodeConfigMode.BASIC)
            else:
                Dsp_Set_Node_Params(node, {GateParamKeys.DETECT_MODE: LevelDetectMode.RMS.value})
            assert set(self.__m_run(node, self.__m_noise(1, 2))) == {GateState.CLOSED}
        except Exception:
            raise
        finally:
            pass

    def test_the_room_floor_does_not_notice_a_switch_to_peak(self) -> None:
        """In steady noise the floor goes on exactly as in a gate that stays with RMS."""
        try:
            floors: list[list[float]] = []
            for mode in LevelDetectMode:
                node = NoiseGateNode(sample_rate=SAMPLE_RATE)
                assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
                self.__m_run(node, self.__m_noise(1, 3))
                Dsp_Set_Node_Params(node, {GateParamKeys.DETECT_MODE: mode.value})
                floors.append([])
                noise = self.__m_noise(1, 4)
                for start in range(0, noise.shape[0], BLOCK):
                    self.__m_run(node, noise[start : start + BLOCK])
                    shown = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
                    assert isinstance(shown, dict)
                    floors[-1].append(float(str(shown[GateTelemetryKeys.AMBIENT_FLOOR_DBFS])))
            assert floors[0] == floors[1]
        except Exception:
            raise
        finally:
            pass
