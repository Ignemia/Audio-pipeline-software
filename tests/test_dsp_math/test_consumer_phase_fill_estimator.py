"""T-CPF-01..03: ConsumerPhaseFillEstimator removes the block-read sawtooth (KD-010)."""

from src.dsp_math import ConsumerPhaseFillEstimator

RATE = 48000
N = 480


class TestConsumerPhaseFillEstimator:
    """Sawtooth-free fill: constant under steady flow, centred, clamped, raw before any read."""

    def test_steady_flow_gives_constant_estimate(self) -> None:
        """T-CPF-01: a producer filling at fs between block reads sees one constant estimate."""
        try:
            est = ConsumerPhaseFillEstimator(RATE)
            period = N / RATE
            values = []
            for step in range(10):
                phase = step / 10.0
                raw = 1000 + round(phase * N)
                values.append(est.m_estimate(raw, 5.0 + phase * period, 5.0, N))
            assert max(values) - min(values) <= 1.0
            assert abs(values[0] - (1000 + N / 2)) <= 1.0
        except Exception:
            raise
        finally:
            pass

    def test_mid_phase_returns_raw_and_mean_is_kept(self) -> None:
        """T-CPF-02: at mid period the estimate equals the raw fill (target calibration kept)."""
        try:
            est = ConsumerPhaseFillEstimator(RATE)
            assert abs(est.m_estimate(900, 1.0 + 0.5 * N / RATE, 1.0, N) - 900.0) < 1e-6
            assert est.m_get_phase(1.0, 1.0, N) == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_clamps_and_falls_back_to_raw(self) -> None:
        """T-CPF-03: late reads clamp at 1.5 periods; no read yet or no rate gives the raw fill."""
        try:
            est = ConsumerPhaseFillEstimator(RATE)
            assert est.m_get_phase(10.0, 1.0, N) == ConsumerPhaseFillEstimator.MAX_PHASE
            assert est.m_estimate(900, 10.0, 1.0, N) == 900.0 - N
            assert est.m_get_phase(0.5, 1.0, N) == 0.0
            assert est.m_estimate(900, 2.0, 1.0, 0) == 900.0
            assert ConsumerPhaseFillEstimator().m_estimate(700, 2.0, 1.0, N) == 700.0
        except Exception:
            raise
        finally:
            pass
