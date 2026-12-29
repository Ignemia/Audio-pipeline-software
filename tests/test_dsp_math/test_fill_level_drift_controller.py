"""FillLevelDriftController: PI fill-level loop for producer-side output ASRC (Task 21-002A)."""

from src.dsp_math import ClockDriftConstants, FillLevelDriftController


class TestFillLevelDriftController:
    """Ratio sign, clamping, convergence against a skewed consumer clock, reset."""

    def test_ratio_direction_and_clamp(self) -> None:
        """Over-full ring -> ratio > 1, under-full -> ratio < 1, never past MAX_DRIFT_RATIO."""
        try:
            ctrl = FillLevelDriftController(48000, 960.0)
            assert abs(ctrl.m_update(960, 128) - 1.0) < 1e-12
            high = [ctrl.m_update(16000, 128) for _ in range(2000)][-1]
            assert 1.0 < high <= 1.0 + ClockDriftConstants.MAX_DRIFT_RATIO + 1e-12
            ctrl.m_reset()
            low = [ctrl.m_update(0, 128) for _ in range(2000)][-1]
            assert 1.0 - ClockDriftConstants.MAX_DRIFT_RATIO - 1e-12 <= low < 1.0
        except Exception:
            raise
        finally:
            pass

    def test_loop_holds_target_against_200ppm_consumer(self) -> None:
        """Simulated device draining 200 ppm fast: fill converges to target, drift ~ -200 ppm."""
        try:
            rate, block, target = 48000, 128, 960.0
            ctrl = FillLevelDriftController(rate, target)
            fill, acc, consumed_acc = target, 0.0, 0.0
            consumer_ratio = 1.0 + 200e-6
            for _ in range(int(25.0 * rate / block)):
                ratio = ctrl.m_update(int(fill), block)
                acc += block / ratio
                produced = int(acc)
                acc -= produced
                consumed_acc += block * consumer_ratio
                consumed = int(consumed_acc)
                consumed_acc -= consumed
                fill += produced - consumed
            # The simulation has no noise: after 25 s the loop is 0.05 ppm and 0.001 ms off.
            assert abs(fill - target) <= 1.0
            assert abs(ctrl.m_get_drift_ppm() + 200.0) < 0.5
            assert abs(ctrl.m_get_fill_ms() - 20.0) < 0.01
        except Exception:
            raise
        finally:
            pass

    def test_configure_and_reset(self) -> None:
        """m_configure re-targets; m_reset clears the integrator."""
        try:
            ctrl = FillLevelDriftController()
            assert ctrl.m_configure(44100, 882.0)
            assert ctrl.m_update(882.0, 128) == 1.0
            for _ in range(500):
                ctrl.m_update(4000, 128)
            assert ctrl.m_get_drift_ppm() != 0.0
            assert ctrl.m_reset() and ctrl.m_get_drift_ppm() == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_hold_ratio_and_reseed_keep_drift(self) -> None:
        """Hold ratio = 1 + integrator, without advancing it; reseed puts the fill on target."""
        try:
            ctrl = FillLevelDriftController(48000, 960.0)
            assert ctrl.m_get_hold_ratio() == 1.0
            for _ in range(300):
                ctrl.m_update(1500, 128)
            drift = ctrl.m_get_drift_ppm()
            assert drift > 0.0
            assert abs(ctrl.m_get_hold_ratio() - (1.0 + drift * 1e-6)) < 1e-12
            assert ctrl.m_get_drift_ppm() == drift
            assert ctrl.m_reseed_fill() and abs(ctrl.m_get_fill_ms() - 20.0) < 1e-9
            assert ctrl.m_get_drift_ppm() == drift
        except Exception:
            raise
        finally:
            pass
