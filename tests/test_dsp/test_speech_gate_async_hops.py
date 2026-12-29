"""Decisions step once per VAD hop (KD-018 C1): no skipped hops, no time credit."""

import math
import time
from typing import Any

import numpy as np

from src.dsp_nodes.speech_gate import SpeechDecisionEngine, SpeechGateParameterConfig
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

HOST_PER_HOP = K.HOP_SILERO * K.RATE // K.MODEL_RATE
QUIET_HOPS = 24
ONSET_MS = 80.0
WAIT_S = 3.0
SETTINGS: dict[str, object] = {
    K.KEY_PRESET: K.PRESET_CUSTOM,
    K.KEY_ON: 0.5,
    K.KEY_OFF: 0.3,
    K.KEY_ONSET: ONSET_MS,
    K.KEY_MIN_HOLD: 200.0,
    K.KEY_HANGOVER: 0.0,
    K.KEY_SMOOTH: 0.0,
    "minLevelDb": -80.0,
}


class TestSpeechGateAsyncHops:
    """The worker queues every hop; the DSP thread runs level gate, smoother and FSM per hop."""

    @staticmethod
    def c_Config(overrides: dict[str, object] | None = None) -> SpeechGateParameterConfig:
        """Build a committed parameter config from SETTINGS plus overrides."""
        try:
            cfg = SpeechGateParameterConfig()
            params: dict[str, object] = {}
            merged = dict(SETTINGS)
            merged.update(overrides or {})
            for key, value in merged.items():
                res = cfg.m_validate(key, value)
                assert res.m_is_ok(), res.m_get_message()
                assert cfg.m_commit(key, res.m_get_data(), params)
            return cfg
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Engine(script: np.ndarray, cfg: SpeechGateParameterConfig) -> SpeechDecisionEngine:
        """Engine around a scripted 32 ms runner, configured and switched to ASYNC_WORKER."""
        try:
            engine = SpeechDecisionEngine(ScriptedVadRunner(script, K.HOP_SILERO), cfg, False)
            assert engine.m_configure_rate(K.RATE, cfg)
            assert engine.m_start_async().m_is_ok()
            return engine
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_WaitForHops(engine: Any, hops: int) -> bool:
        """Block until the worker has inferred `hops` hops (the scripted runner counts them)."""
        try:
            deadline = time.time() + WAIT_S
            while engine.m_get_host().m_get_runner().m_index < hops:
                if time.time() > deadline:
                    return False
                time.sleep(0.001)
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Drive(engine: Any, block: int, total_hops: int) -> tuple[bool, int]:
        """Feed blocks, letting the worker finish each one so drains carry several hops.

        Returns (gate was ever open after a block, hops stepped by the engine).
        """
        try:
            sig = H.s_Tone(total_hops * HOST_PER_HOP / K.RATE)
            opened, stepped, fed = False, 0, 0
            for start in range(0, sig.shape[0], block):
                chunk = np.ascontiguousarray(sig[start : start + block])
                stepped += engine.m_run(chunk, chunk.shape[0])
                opened = opened or engine.m_is_open()
                fed += chunk.shape[0]
                assert TestSpeechGateAsyncHops.c_WaitForHops(engine, fed // HOST_PER_HOP)
            stepped += engine.m_run(sig[:0], 0)
            return opened or engine.m_is_open(), stepped
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Script(high_at: int, high_hops: int) -> np.ndarray:
        """Quiet hops with a run of `high_hops` p = 0.95 hops starting at index high_at."""
        try:
            script = np.zeros(high_at + 40, dtype=np.float32)
            script[high_at : high_at + high_hops] = 0.95
            return script
        except Exception:
            raise
        finally:
            pass

    def test_single_high_hop_never_opens_at_any_block_size(self) -> None:
        """One 32 ms hop above onThresh is shorter than onsetMs 80, whatever the batching.

        Before the fix the engine read only the newest hop and credited it 32 ms per hop
        that arrived in the block, so a lone spike at the end of a 3-hop batch opened the gate.
        """
        try:
            blocks = (HOST_PER_HOP, 2048, 2 * HOST_PER_HOP, 3 * HOST_PER_HOP, 4 * HOST_PER_HOP)
            for block in blocks:
                for high_at in range(QUIET_HOPS, QUIET_HOPS + 4):
                    script = self.c_Script(high_at, 1)
                    engine = self.c_Engine(script, self.c_Config())
                    try:
                        opened, stepped = self.c_Drive(engine, block, high_at + 8)
                    finally:
                        assert engine.m_stop_async().m_is_ok()
                    assert stepped >= high_at + 1, (block, high_at, stepped)
                    assert not opened, (block, high_at)
        except Exception:
            raise
        finally:
            pass

    def test_onset_counts_real_hop_time(self) -> None:
        """Two high hops (64 ms) stay below onsetMs 80; three (96 ms) open the gate."""
        try:
            for high_hops, expect_open in ((2, False), (3, True)):
                for block in (2048, 4 * HOST_PER_HOP):
                    engine = self.c_Engine(self.c_Script(QUIET_HOPS, high_hops), self.c_Config())
                    try:
                        opened, _ = self.c_Drive(engine, block, QUIET_HOPS + 10)
                    finally:
                        assert engine.m_stop_async().m_is_ok()
                    assert opened is expect_open, (high_hops, block)
        except Exception:
            raise
        finally:
            pass

    def test_smoother_steps_once_per_hop(self) -> None:
        """With smoothMs = hop length the smoothed p after k high hops is 1 - e^-k."""
        try:
            cfg = self.c_Config({K.KEY_SMOOTH: 32.0})
            script = np.ones(80, dtype=np.float32)
            engine = self.c_Engine(script, cfg)
            try:
                _, stepped = self.c_Drive(engine, 4 * HOST_PER_HOP, 6)
            finally:
                assert engine.m_stop_async().m_is_ok()
            expected = 1.0 - math.exp(-float(stepped))
            assert stepped >= 6
            assert abs(engine.m_get_probability() - expected) < 1e-4
        except Exception:
            raise
        finally:
            pass

    def test_one_inline_block_longer_than_the_queue_steps_every_hop(self) -> None:
        """SYNCHRONOUS shares the hop queue: a long block must not drop decisions."""
        try:
            hops = 300  # more than HOP_QUEUE_CAPACITY
            script = np.ones(hops, dtype=np.float32)
            engine = SpeechDecisionEngine(
                ScriptedVadRunner(script, K.HOP_SILERO), self.c_Config(), False
            )
            assert engine.m_configure_rate(K.RATE, self.c_Config())
            block = np.zeros((hops + 1) * HOST_PER_HOP, dtype=np.float32)
            assert engine.m_run(block, hops * HOST_PER_HOP + K.RATE // 100) == hops
            assert engine.m_get_host().m_get_worker().m_get_dropped_hops() == 0
        except Exception:
            raise
        finally:
            pass

    def test_hop_queue_drains_in_order_and_resets(self) -> None:
        """m_drain_hops returns queued decisions oldest first; m_reset empties the queue."""
        try:
            script = np.arange(1, 9, dtype=np.float32) / 10.0
            engine = self.c_Engine(script, self.c_Config())
            worker = engine.m_get_host().m_get_worker()
            out = np.zeros(16, dtype=np.float32)
            try:
                worker.m_push(H.s_Tone(5 * HOST_PER_HOP / K.RATE), 5 * HOST_PER_HOP)
                assert self.c_WaitForHops(engine, 5)
                assert worker.m_drain_hops(out[:3]) == 3
                assert worker.m_drain_hops(out[3:]) == 2
                assert np.allclose(out[:5], script[:5])
                assert worker.m_drain_hops(out) == 0
                worker.m_push(H.s_Tone(2 * HOST_PER_HOP / K.RATE), 2 * HOST_PER_HOP)
                assert self.c_WaitForHops(engine, 7)
                assert worker.m_get_dropped_hops() == 0
            finally:
                assert engine.m_stop_async().m_is_ok()
            assert worker.m_reset()
            assert worker.m_drain_hops(out) == 0
        except Exception:
            raise
        finally:
            pass
