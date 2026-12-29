"""Plan 13-001c: Noise Gate look-ahead (pre-open) keeps soft word onsets and tails."""

import numpy as np
import pytest

from src.dsp_nodes.gate import GateConstants, GateParamKeys, GateTelemetryKeys, NoiseGateNode

RATE = 48000
BLOCK = 256
ONSET = 24000  # 0.5 s of silence first
RAMP = 960  # 20 ms log build-up from -60 dBFS to -10 dBFS
BELOW = 576  # first 12 ms of the ramp stay below the -30 dBFS open threshold


class TestNoiseGateLookahead:
    """Ramped onset below the open threshold, then loud speech-like tone."""

    @staticmethod
    def c_Node(lookahead_ms: float, hold_ms: float = 150.0) -> NoiseGateNode:
        """Peak-detecting gate, -30 dBFS open threshold, no auto floor, -80 dB floor."""
        try:
            node = NoiseGateNode(sample_rate=RATE)
            params: dict[str, object] = {
                GateParamKeys.THRESH: -30.0,
                GateParamKeys.CLOSE_THRESH: -36.0,
                GateParamKeys.ATTACK: 0.5,
                GateParamKeys.HOLD: hold_ms,
                GateParamKeys.RELEASE: 20.0,
                GateParamKeys.FLOOR: -80.0,
                GateParamKeys.DETECT_MODE: "Peak",
                GateParamKeys.SIDECHAIN_ENABLED: False,
                GateParamKeys.AUTO_FLOOR_MARGIN: False,
                GateParamKeys.LOOKAHEAD_MS: lookahead_ms,
            }
            for key, value in params.items():
                assert node.m_set_parameter(key, value).m_is_ok(), key
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Signal(total: int = 48000, stop: int | None = None) -> np.ndarray:
        """Silence, a 20 ms ramped 1 kHz onset, then a steady -10 dBFS tone (until stop)."""
        try:
            t = np.arange(total) / RATE
            env = np.zeros(total)
            env[ONSET : ONSET + RAMP] = np.logspace(-3.0, -0.5, RAMP)
            env[ONSET + RAMP :] = 10 ** (-0.5)
            if stop is not None:
                env[stop:] = 0.0
            return (env * np.sin(2 * np.pi * 1000.0 * t)).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Run(node: NoiseGateNode, sig: np.ndarray) -> np.ndarray:
        """Process block by block."""
        try:
            out = np.zeros_like(sig)
            for i in range(0, sig.shape[0], BLOCK):
                out[i : i + BLOCK] = node.m_process(sig[i : i + BLOCK].copy())
            return out
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_OnsetRetention(out: np.ndarray, sig: np.ndarray, delay: int) -> float:
        """Output/input energy over the sub-threshold part of the ramp (the soft build-up)."""
        try:
            a, b = ONSET, ONSET + BELOW
            e_in = float(np.sum(sig[a:b].astype(np.float64) ** 2))
            e_out = float(np.sum(out[a + delay : b + delay].astype(np.float64) ** 2))
            return e_out / e_in
        except Exception:
            raise
        finally:
            pass

    def test_default_is_zero_and_bit_identical(self) -> None:
        """lookaheadMs defaults to 0: no delay, no latency telemetry key (golden parity)."""
        try:
            sig = self.c_Signal()
            plain = self.c_Run(NoiseGateNode(sample_rate=RATE), sig)
            node = NoiseGateNode(sample_rate=RATE)
            assert node.m_get_parameter(GateParamKeys.LOOKAHEAD_MS).m_get_data() == 0.0
            assert node.m_set_parameter(GateParamKeys.LOOKAHEAD_MS, 0.0).m_is_ok()
            assert np.array_equal(self.c_Run(node, sig), plain)
            assert node.m_get_latency_samples() == 0
            metrics = node.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert GateTelemetryKeys.LATENCY_SAMPLES not in metrics
        except Exception:
            raise
        finally:
            pass

    def test_lookahead_keeps_the_soft_build_up(self) -> None:
        """D = 20 ms keeps >= 95 % of the sub-threshold build-up; without look-ahead it is muted."""
        try:
            sig = self.c_Signal()
            base = self.c_OnsetRetention(self.c_Run(self.c_Node(0.0), sig), sig, 0)
            node = self.c_Node(20.0)
            ahead = self.c_OnsetRetention(self.c_Run(node, sig), sig, 960)
            assert base < 0.01
            assert ahead >= 0.95
            assert node.m_get_latency_samples() == 960
            metrics = node.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert metrics[GateTelemetryKeys.LATENCY_SAMPLES] == 960
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("old_ms", "new_ms"), [(0.0, 50.0), (50.0, 0.0), (10.0, 20.0)])
    def test_a_changed_lookahead_leaves_no_hole(self, old_ms: float, new_ms: float) -> None:
        """The tone goes on at its level, without the silence of an empty delay line."""
        try:
            time_s = np.arange(RATE) / RATE
            tone = (0.3 * np.sin(2 * np.pi * 100.0 * time_s)).astype(np.float32)
            node = self.c_Node(old_ms)
            change = BLOCK * 100
            before = self.c_Run(node, tone[:change])
            assert node.m_set_parameter(GateParamKeys.LOOKAHEAD_MS, new_ms).m_is_ok()
            out = np.concatenate((before, self.c_Run(node, tone[change:])))
            around = out[change - 480 : change + 4800]
            loudest = [float(np.max(np.abs(part))) for part in np.split(around, 11)]
            assert min(loudest) > 0.25, loudest
            assert float(np.max(np.abs(np.diff(around)))) < 0.006
        except Exception:
            raise
        finally:
            pass

    def test_tail_is_not_released_early(self) -> None:
        """Effective hold = hold + D: with hold 0 the last D samples of the word still pass."""
        try:
            stop = 36000
            sig = self.c_Signal(stop=stop)
            out = self.c_Run(self.c_Node(20.0, hold_ms=0.0), sig)
            tail_in = sig[stop - 480 : stop]
            tail_out = out[stop - 480 + 960 : stop + 960]
            ratio = float(np.sum(tail_out.astype(np.float64) ** 2)) / float(
                np.sum(tail_in.astype(np.float64) ** 2)
            )
            assert ratio >= 0.95
        except Exception:
            raise
        finally:
            pass

    def test_out_of_range_is_rejected_and_range_constants(self) -> None:
        """Only 0-50 ms is accepted; the chain default is 20 ms (plan 13-001c O1)."""
        try:
            node = NoiseGateNode(sample_rate=RATE)
            for bad in (-1.0, 50.5, float("nan"), "fast"):
                assert node.m_set_parameter(GateParamKeys.LOOKAHEAD_MS, bad).m_is_err()
            assert node.m_set_parameter(GateParamKeys.LOOKAHEAD_MS, 50.0).m_is_ok()
            assert node.m_get_latency_samples() == 2400
            assert GateConstants.CHAIN_DEFAULT_LOOKAHEAD_MS == 20.0
        except Exception:
            raise
        finally:
            pass
