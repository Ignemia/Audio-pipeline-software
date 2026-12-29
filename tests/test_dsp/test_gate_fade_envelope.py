"""GateFadeEnvelope: raised-cosine click-free gain (plan G2)."""

import math

import numpy as np
import pytest

from src.dsp_nodes.speech_gate import GateFadeEnvelope
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness
from tests.support.speech_gate_test_constants import SpeechGateTestConstants

FLOOR_DB = -120.0


class TestGateFadeEnvelope:
    """Ramp durations, slope bound, floor, forced fades."""

    @staticmethod
    def c_Make(
        attack: float = 5.0, release: float = 40.0, floor_db: float = FLOOR_DB
    ) -> GateFadeEnvelope:
        """Build a closed envelope at 48 kHz."""
        try:
            env = GateFadeEnvelope()
            assert env.m_configure(SpeechGateTestConstants.RATE, attack, release, floor_db)
            assert env.m_reset(False)
            return env
        except Exception:
            raise
        finally:
            pass

    def test_the_node_opens_with_attack_and_closes_with_release(self) -> None:
        """With 5 and 200 ms set on the node, the output ramps up fast and down slowly."""
        try:
            rate = SpeechGateTestConstants.RATE
            speech = np.zeros(150, dtype=np.float32)  # 20 ms hops: one second of each
            speech[50:100] = 1.0
            node = SpeechGateHarness.s_Make(
                ScriptedVadRunner(speech, SpeechGateTestConstants.HOP_20MS),
                {
                    SpeechGateTestConstants.KEY_PRESET: SpeechGateTestConstants.PRESET_CUSTOM,
                    SpeechGateTestConstants.KEY_ONSET: 0.0,
                    SpeechGateTestConstants.KEY_HANGOVER: 0.0,
                    SpeechGateTestConstants.KEY_MIN_HOLD: 0.0,
                    SpeechGateTestConstants.KEY_SMOOTH: 0.0,
                    SpeechGateTestConstants.KEY_LOOKAHEAD: 20,
                    SpeechGateTestConstants.KEY_ATTACK: 5.0,
                    SpeechGateTestConstants.KEY_RELEASE: 200.0,
                },
            )
            signal = np.full(3 * rate, 0.5, dtype=np.float32)
            gain = SpeechGateHarness.s_Run(node, signal) / 0.5
            gain = gain[rate // 2 :]  # the gate has closed after its warm-up
            ramp = (gain > 0.001) & (gain < 0.999)
            fully_open = int(np.argmax(gain >= 0.999))
            assert fully_open > 0
            # The raised cosine spends 96 % of its time between these two gains.
            rise_ms = 1000.0 * np.count_nonzero(ramp[:fully_open]) / rate
            fall_ms = 1000.0 * np.count_nonzero(ramp[fully_open:]) / rate
            assert rise_ms == pytest.approx(0.96 * 5.0, abs=0.5)
            assert fall_ms == pytest.approx(0.96 * 200.0, abs=5.0)
        except Exception:
            raise
        finally:
            pass

    def test_attack_and_release_durations_within_one_sample(self) -> None:
        """Opening takes attackMs, closing takes releaseMs (+-1 sample)."""
        try:
            env = self.c_Make()
            g = np.zeros(SpeechGateTestConstants.RATE // 4, dtype=np.float32)
            env.m_fill_gain(g, g.shape[0], True)
            n_attack = int(5.0 * SpeechGateTestConstants.RATE / 1000.0)
            assert g[n_attack - 2] < 1.0 and abs(float(g[n_attack + 1]) - 1.0) < 1e-6
            env.m_fill_gain(g, g.shape[0], False)
            n_rel = int(40.0 * SpeechGateTestConstants.RATE / 1000.0)
            assert g[n_rel - 2] > 1e-6 and g[n_rel + 2] <= 1e-5
        except Exception:
            raise
        finally:
            pass

    def test_slope_is_bounded_by_raised_cosine(self) -> None:
        """max |dg| <= 1.05 * (1 - floor) * pi / (2 N) for the 5 ms attack at 48 kHz."""
        try:
            env = self.c_Make(attack=5.0)
            g = np.zeros(2048, dtype=np.float32)
            env.m_fill_gain(g, g.shape[0], True)
            n = 5.0 * SpeechGateTestConstants.RATE / 1000.0
            bound = 1.05 * math.pi / (2.0 * n)
            assert float(np.max(np.abs(np.diff(g)))) <= bound
        except Exception:
            raise
        finally:
            pass

    def test_floor_is_honoured_and_force_close_fades_never_steps(self) -> None:
        """Closed gain equals floorDb; m_force_closed() closes over releaseMs while speech is on."""
        try:
            env = self.c_Make(floor_db=-40.0)
            floor = 10.0 ** (-40.0 / 20.0)
            g = np.zeros(4096, dtype=np.float32)
            env.m_fill_gain(g, g.shape[0], False)
            assert abs(float(g[-1]) - floor) < 1e-6
            env.m_fill_gain(g, g.shape[0], True)
            last = float(g[-1])
            assert abs(last - 1.0) < 1e-6
            assert env.m_force_closed()
            env.m_fill_gain(g, g.shape[0], True)
            n_rel = int(40.0 * SpeechGateTestConstants.RATE / 1000.0)
            bound = 1.05 * (1.0 - floor) * math.pi / (2.0 * n_rel)
            assert float(np.max(np.abs(np.diff(g, prepend=last)))) <= bound
            assert g[n_rel - 40] > floor + 1e-4
            np.testing.assert_allclose(g[n_rel + 1 :], floor, atol=1e-7)
            env.m_fill_gain(g, g.shape[0], True)  # the force ends at the floor
            assert abs(float(g[-1]) - 1.0) < 1e-6
        except Exception:
            raise
        finally:
            pass

    def test_a_change_of_direction_mid_fade_does_not_step(self) -> None:
        """Closing and reopening halfway through a ramp continues from the current gain."""
        try:
            env = self.c_Make(floor_db=-40.0)
            parts: list[np.ndarray] = []
            for count, target_open in ((120, True), (600, False), (120, True), (2048, False)):
                g = np.zeros(count, dtype=np.float32)
                env.m_fill_gain(g, count, target_open)
                parts.append(g)
            joined = np.concatenate(parts)
            bound = 1.05 * math.pi / (2.0 * 5.0 * SpeechGateTestConstants.RATE / 1000.0)
            assert float(np.max(np.abs(np.diff(joined)))) <= bound
            assert 0.3 < float(parts[0][-1]) < 0.7  # really halfway through the attack
            assert float(parts[1][-1]) < float(parts[0][-1]) < float(parts[2][-1])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [16, 64, 512])
    @pytest.mark.parametrize("is_opening", [True, False])
    @pytest.mark.parametrize(("floor_db", "moved_db"), [(-80.0, -12.0), (-12.0, -80.0)])
    def test_a_closed_level_moved_during_a_fade_glides(
        self, floor_db: float, moved_db: float, is_opening: bool, block: int
    ) -> None:
        """Half-way through an attack or a release: no step, and it ends exactly at the target."""
        try:
            attack_ms, release_ms = 20.0, 40.0
            env = self.c_Make(attack_ms, release_ms, floor_db)
            samples_per_ms = SpeechGateTestConstants.RATE // 1000
            gains: list[np.ndarray] = []

            def fade(milliseconds: float, is_open: bool) -> bool:
                """Move toward is_open for at least that long, block by block."""
                try:
                    for _ in range(math.ceil(milliseconds * samples_per_ms / block)):
                        gain = np.zeros(block, dtype=np.float32)
                        assert env.m_fill_gain(gain, block, is_open) == block
                        gains.append(gain)
                    return True
                except Exception:
                    raise
                finally:
                    pass

            if not is_opening:
                fade(2.0 * attack_ms, True)
                assert env.m_is_unity()
            fade((attack_ms if is_opening else release_ms) / 2.0, is_opening)
            assert not env.m_is_unity() and not env.m_is_closed()
            assert env.m_configure(SpeechGateTestConstants.RATE, attack_ms, release_ms, moved_db)
            assert env.m_is_floor_gliding()
            fade(2.0 * release_ms, is_opening)
            assert gains[-1][-1] == np.float32(1.0 if is_opening else 10.0 ** (moved_db / 20.0))
            fade(2.0 * release_ms, False)
            np.testing.assert_allclose(gains[-1], 10.0 ** (moved_db / 20.0), rtol=1e-6)
            assert not env.m_is_floor_gliding()
            glide = abs(10.0 ** (moved_db / 20.0) - 10.0 ** (floor_db / 20.0))
            fastest = (math.pi / 2.0) / (attack_ms * samples_per_ms)
            allowed = fastest + glide / (release_ms * samples_per_ms)
            assert float(np.max(np.abs(np.diff(np.concatenate(gains))))) <= 1.01 * allowed
        except Exception:
            raise
        finally:
            pass
