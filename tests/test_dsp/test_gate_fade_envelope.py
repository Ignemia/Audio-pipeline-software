"""GateFadeEnvelope: raised-cosine click-free gain (plan G2)."""

import math
from typing import Any

import numpy as np

from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

FLOOR_DB = -120.0


class TestGateFadeEnvelope:
    """Ramp durations, slope bound, floor, forced fades."""

    @staticmethod
    def c_Make(attack: float = 5.0, release: float = 40.0, floor_db: float = FLOOR_DB) -> Any:
        """Build a closed envelope at 48 kHz."""
        try:
            cls = M13PlanLoader.s_Require(K.MODULE_NODES, "GateFadeEnvelope")
            env = cls()
            assert env.m_configure(K.RATE, attack, release, floor_db)
            assert env.m_reset(False)
            return env
        except Exception:
            raise
        finally:
            pass

    def test_attack_and_release_durations_within_one_sample(self) -> None:
        """Opening takes attackMs, closing takes releaseMs (+-1 sample)."""
        try:
            env = self.c_Make()
            g = np.zeros(K.RATE // 4, dtype=np.float32)
            env.m_fill_gain(g, g.shape[0], True)
            n_attack = int(5.0 * K.RATE / 1000.0)
            assert g[n_attack - 2] < 1.0 and abs(float(g[n_attack + 1]) - 1.0) < 1e-6
            env.m_fill_gain(g, g.shape[0], False)
            n_rel = int(40.0 * K.RATE / 1000.0)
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
            n = 5.0 * K.RATE / 1000.0
            bound = 1.05 * math.pi / (2.0 * n)
            assert float(np.max(np.abs(np.diff(g)))) <= bound
        except Exception:
            raise
        finally:
            pass

    def test_floor_is_honoured_and_force_close_fades_never_steps(self) -> None:
        """Closed gain equals floorDb; m_force(False) from open fades over releaseMs."""
        try:
            env = self.c_Make(floor_db=-40.0)
            g = np.zeros(4096, dtype=np.float32)
            env.m_fill_gain(g, g.shape[0], False)
            assert abs(float(g[-1]) - 10.0 ** (-40.0 / 20.0)) < 1e-6
            env.m_fill_gain(g, g.shape[0], True)
            assert abs(float(g[-1]) - 1.0) < 1e-6
            assert env.m_force(False)
            env.m_fill_gain(g, g.shape[0], False)
            assert float(np.max(np.abs(np.diff(g)))) < 0.05
            assert env.m_force(False)
        except Exception:
            raise
        finally:
            pass
