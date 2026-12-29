"""The gate learns the noise of the room also when it starts while somebody talks."""

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode
from src.dsp_math import LevelDetectMode
from src.dsp_nodes.gate import GateConstants, GateParamKeys, GateState, NoiseGateNode
from src.dsp_nodes.gate.start_noise_floor import StartNoiseFloor
from tests.support.sample_audio import SampleAudio
from tests.test_dsp.utils import Dsp_Set_Node_Params

SAMPLE_RATE = 48000
BLOCK = 480  # 10 ms
PAUSE_POWER = 10.0 ** (-48.0 / 10.0)


class TestGateStartWhileTalking:
    """Starts in the middle of a word, in quiet and in noise, and in a room without a voice."""

    def __m_run(self, mode: LevelDetectMode, signal: np.ndarray) -> tuple[np.ndarray, list[bool]]:
        """Return the output and whether the gate was open after each block."""
        try:
            node = NoiseGateNode(sample_rate=SAMPLE_RATE)
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            Dsp_Set_Node_Params(node, {GateParamKeys.DETECT_MODE: mode.value})
            out: list[np.ndarray] = []
            is_open: list[bool] = []
            for start in range(0, signal.shape[0] - BLOCK + 1, BLOCK):
                block = signal[start : start + BLOCK].astype(np.float32)
                out.append(np.array(node.m_process(block)))
                is_open.append(
                    node.m_get_gate_state() not in (GateState.CLOSED, GateState.RELEASE)
                )
            return np.concatenate(out), is_open
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("mode", list(LevelDetectMode))
    @pytest.mark.parametrize("start_s", [12.44, 5.12])
    def test_a_start_inside_a_word_does_not_cut_it(
        self, mode: LevelDetectMode, start_s: float
    ) -> None:
        """The voice is not taken for the room: these starts lost 200 ms or more before."""
        try:
            speech = SampleAudio.s_Named("speaker_2_clean", 14.0)[int(start_s * SAMPLE_RATE) :]
            speech = speech[: SAMPLE_RATE // 5]
            out, _ = self.__m_run(mode, speech)
            loss_db = 10.0 * np.log10(np.sum(speech**2) / (np.sum(out**2) + 1e-12))
            assert loss_db < 3.0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("mode", list(LevelDetectMode))
    @pytest.mark.parametrize("noise_gain", [1.0, 0.3, 0.1])
    def test_noise_is_kept_out_of_the_pauses_after_such_a_start(
        self, mode: LevelDetectMode, noise_gain: float
    ) -> None:
        """The gaps between words show the noise, long before 200 ms of it are heard alone."""
        try:
            first, length = 2 * SAMPLE_RATE + SAMPLE_RATE // 2, 10 * SAMPLE_RATE
            clean = SampleAudio.s_Named("speaker_1_clean", 13.0)[first : first + length]
            noisy = SampleAudio.s_Named("speaker_1_noisy", 13.0)[first : first + length]
            _, is_open = self.__m_run(mode, clean + noise_gain * (noisy - clean))
            power = np.mean(clean.reshape(-1, BLOCK) ** 2, axis=1)
            pause = open_in_pause = heard = 0
            for value, opened in zip(power.tolist(), is_open, strict=True):
                pause = pause + 1 if value < PAUSE_POWER else 0
                if pause > 35:  # hold time and release are over
                    heard += 1
                    open_in_pause += int(opened)
            assert heard > 20
            assert open_in_pause <= 10  # 100 ms in 10 s
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("mode", list(LevelDetectMode))
    @pytest.mark.parametrize("level_db", [-60.0, -45.0, -30.0])
    def test_room_noise_alone_never_opens_the_gate(
        self, mode: LevelDetectMode, level_db: float
    ) -> None:
        """Steady noise from the first sample on is the room."""
        try:
            noise = np.random.default_rng(4).normal(0.0, 10.0 ** (level_db / 20.0), 2 * SAMPLE_RATE)
            _, is_open = self.__m_run(mode, noise)
            assert not any(is_open)
        except Exception:
            raise
        finally:
            pass

    def test_the_lowest_piece_gives_the_floor(self) -> None:
        """The floor only falls, stays in its limits and ignores a loud voice at first."""
        try:
            floor = StartNoiseFloor(SAMPLE_RATE)
            piece = SAMPLE_RATE * int(GateConstants.FLOOR_START_PIECE_MS) // 1000
            assert not floor.m_add_block(-20.0, piece // 2)
            assert floor.m_add_block(-20.0, piece // 2)
            assert floor.m_get_floor_dbfs(is_first_window=True) == GateConstants.FLOOR_INIT_DBFS
            ceiling = GateConstants.FLOOR_STATIONARY_CEILING_DBFS
            assert floor.m_get_floor_dbfs(is_first_window=False) == ceiling
            assert floor.m_add_block(-50.0, piece)
            expected = -50.0 + GateConstants.FLOOR_START_LIFT_DB
            assert floor.m_get_floor_dbfs(is_first_window=True) == expected
            assert floor.m_add_block(-40.0, piece)
            assert floor.m_get_floor_dbfs(is_first_window=False) == expected
            assert floor.m_add_block(-94.0, piece)
            assert floor.m_get_floor_dbfs(is_first_window=False) == GateConstants.FLOOR_INIT_DBFS
        except Exception:
            raise
        finally:
            pass
