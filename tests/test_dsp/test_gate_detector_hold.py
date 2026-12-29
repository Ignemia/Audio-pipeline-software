"""Both detectors of the gate keep it open while a sound goes on, and let go of it alike."""

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode
from src.dsp_math import DspUnitConverter, LevelDetectMode
from src.dsp_nodes.gate import GateParamKeys, GateState, NoiseGateNode
from tests.support.sample_audio import SampleAudio
from tests.test_dsp.utils import Dsp_Set_Node_Params

SAMPLE_RATE = 48000
BLOCK = 48  # 1 ms
OPEN_DB = -30.0
CLOSE_DB = -36.0
SINE_CREST_DB = 3.01
SPEECH = "speaker_1_clean"


class TestGateDetectorHold:
    """Hold time and close threshold with the detectors Peak and RMS."""

    def __m_open_per_block(
        self,
        mode: LevelDetectMode,
        signal: np.ndarray,
        hold_ms: float,
        overrides: dict[str, object] | None = None,
        block: int = BLOCK,
    ) -> list[GateState]:
        """Run the signal through a gate and return its state after each block."""
        try:
            node = NoiseGateNode(sample_rate=SAMPLE_RATE)
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            settings: dict[str, object] = {
                GateParamKeys.THRESH: OPEN_DB,
                GateParamKeys.CLOSE_THRESH: CLOSE_DB,
                GateParamKeys.DETECT_MODE: mode.value,
                GateParamKeys.HOLD: hold_ms,
                GateParamKeys.SIDECHAIN_ENABLED: False,
                GateParamKeys.AUTO_FLOOR_MARGIN: False,
            }
            Dsp_Set_Node_Params(node, settings | (overrides or {}))
            states: list[GateState] = []
            for start in range(0, signal.shape[0] - block + 1, block):
                node.m_process(signal[start : start + block].astype(np.float32))
                states.append(node.m_get_gate_state())
            return states
        except Exception:
            raise
        finally:
            pass

    def __m_tone(self, mode: LevelDetectMode, freq_hz: float, levels_db: np.ndarray) -> np.ndarray:
        """Return a sine whose level, as the detector reads it, is levels_db per sample."""
        try:
            crest_db = 0.0 if mode == LevelDetectMode.PEAK else SINE_CREST_DB
            time_s = np.arange(levels_db.shape[0]) / SAMPLE_RATE
            amp = 10.0 ** ((levels_db + crest_db) / 20.0)
            return amp * np.sin(2.0 * np.pi * freq_hz * time_s)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("mode", list(LevelDetectMode))
    @pytest.mark.parametrize("freq_hz", [100.0, 1000.0])
    @pytest.mark.parametrize("hold_ms", [0.0, 150.0, 400.0])
    def test_a_tone_is_open_until_its_end_plus_the_hold_time(
        self, mode: LevelDetectMode, freq_hz: float, hold_ms: float
    ) -> None:
        """A tone 3 dB above the open threshold stays OPEN; then the hold time counts."""
        try:
            levels = np.full(SAMPLE_RATE * 3 // 2, OPEN_DB + 3.0)
            levels[SAMPLE_RATE // 2 :] = -200.0
            states = self.__m_open_per_block(mode, self.__m_tone(mode, freq_hz, levels), hold_ms)
            assert set(states[50:500]) == {GateState.OPEN}
            is_open = [state in (GateState.OPEN, GateState.HOLD) for state in states]
            last_open = max(index for index, value in enumerate(is_open) if value)
            # The level needs about 30 ms to fall by the 9 dB to the close threshold.
            assert last_open - 499 == pytest.approx(30.0 + hold_ms, abs=5.0)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("mode", list(LevelDetectMode))
    @pytest.mark.parametrize("hold_ms", [0.0, 150.0])
    def test_a_tone_between_the_thresholds_keeps_the_gate_open(
        self, mode: LevelDetectMode, hold_ms: float
    ) -> None:
        """Opened by a loud start, the gate stays open above the close threshold."""
        try:
            levels = np.full(SAMPLE_RATE, OPEN_DB - 3.0)
            levels[: SAMPLE_RATE // 5] = OPEN_DB + 10.0
            states = self.__m_open_per_block(mode, self.__m_tone(mode, 300.0, levels), hold_ms)
            assert set(states[50:]) == {GateState.OPEN}
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("mode", list(LevelDetectMode))
    def test_a_short_gap_before_a_quieter_sound_is_not_the_end(self, mode: LevelDetectMode) -> None:
        """A sound above the close threshold that comes back within the hold time stays open."""
        try:
            levels = np.full(SAMPLE_RATE, OPEN_DB - 3.0)
            levels[: SAMPLE_RATE // 5] = OPEN_DB + 10.0
            levels[SAMPLE_RATE // 5 : SAMPLE_RATE * 3 // 10] = -200.0  # 100 ms
            states = self.__m_open_per_block(mode, self.__m_tone(mode, 300.0, levels), 150.0)
            assert GateState.HOLD in states[200:300]
            assert set(states[50:]) <= {GateState.OPEN, GateState.HOLD}
            assert states[-1] == GateState.OPEN
        except Exception:
            raise
        finally:
            pass

    def test_speech_opens_the_gate_about_as_often_with_both_detectors(self) -> None:
        """12 s of real speech without a hold time: the peak detector opened 83 times before."""
        try:
            speech = SampleAudio.s_Named(SPEECH, 12.0)
            overrides: dict[str, object] = {
                GateParamKeys.THRESH: -48.0,
                GateParamKeys.CLOSE_THRESH: -54.0,
                GateParamKeys.SIDECHAIN_ENABLED: True,
                GateParamKeys.AUTO_FLOOR_MARGIN: True,
            }
            openings: dict[LevelDetectMode, int] = {}
            for mode in LevelDetectMode:
                states = self.__m_open_per_block(mode, speech, 0.0, overrides, block=512)
                is_open = [s not in (GateState.CLOSED, GateState.RELEASE) for s in states]
                edges = zip(is_open, is_open[1:], strict=False)
                openings[mode] = sum(now and not before for before, now in edges)
            assert 5 <= openings[LevelDetectMode.RMS] <= 20
            assert abs(openings[LevelDetectMode.PEAK] - openings[LevelDetectMode.RMS]) <= 5
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("mode", list(LevelDetectMode))
    @pytest.mark.parametrize("hold_ms", [0.0, 500.0])
    def test_room_noise_does_not_hold_the_gate_open(
        self, mode: LevelDetectMode, hold_ms: float
    ) -> None:
        """With the automatic margin the gate shuts again over steady noise after a sound."""
        try:
            noise = np.random.default_rng(1).normal(0.0, 1.0, 6 * SAMPLE_RATE)
            noise *= DspUnitConverter.s_DbToLinear(-50.0)
            burst = slice(3 * SAMPLE_RATE, 3 * SAMPLE_RATE + SAMPLE_RATE // 5)
            noise[burst] += 0.2 * np.sin(2.0 * np.pi * 600.0 * np.arange(9600) / SAMPLE_RATE)
            overrides: dict[str, object] = {
                GateParamKeys.THRESH: -70.0,
                GateParamKeys.CLOSE_THRESH: -76.0,
                GateParamKeys.SIDECHAIN_ENABLED: True,
                GateParamKeys.AUTO_FLOOR_MARGIN: True,
            }
            states = self.__m_open_per_block(mode, noise, hold_ms, overrides, block=480)
            is_open = [s not in (GateState.CLOSED, GateState.RELEASE) for s in states]
            assert is_open[310]
            assert not any(is_open[200:300])
            assert not any(is_open[400:])  # 800 ms after the sound
        except Exception:
            raise
        finally:
            pass
