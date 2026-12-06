"""Real-time safety of SpeechGateNode.m_process_core (AGENTS: no alloc / locks / I/O)."""

import inspect
import tracemalloc

import numpy as np

from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_harness import SpeechGateHarness as H
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K

BASE = {
    K.KEY_PRESET: K.PRESET_CUSTOM,
    K.KEY_ONSET: 0.0,
    K.KEY_HANGOVER: 0.0,
    K.KEY_MIN_HOLD: 0.0,
    K.KEY_SMOOTH: 0.0,
    K.KEY_LOOKAHEAD: 40,
}
ALLOC_BUDGET_BYTES = 2048
FORBIDDEN = (
    "np.zeros(",
    "np.empty(",
    "np.concatenate(",
    "np.append(",
    "threading.Lock",
    ".acquire(",
    "time.sleep(",
    "open(",
    "print(",
)


class TestSpeechGateRealtime:
    """Zero steady-state allocation, no forbidden calls, bounded ring behaviour."""

    def test_no_allocation_in_steady_state(self) -> None:
        """tracemalloc: 300 more steady-state blocks grow speech_gate / dsp_math by < 2 KB.

        Tracing starts one window early so the scalars that attribute stores replace every
        block are already tracked; any per-block leak (>= 8 B) exceeds the budget.
        """
        try:
            node = H.s_Make(ScriptedVadRunner(H.s_Flat(2000, 0.9), K.HOP_20MS), BASE)
            sig = H.s_Tone(2.0)
            H.s_Run(node, sig)
            blocks = [
                np.ascontiguousarray(sig[i : i + K.BLOCK]) for i in range(0, 300 * K.BLOCK, K.BLOCK)
            ]
            tracemalloc.start()
            try:
                for b in blocks:
                    node.m_process(b)
                before = tracemalloc.take_snapshot()
                for b in blocks:
                    node.m_process(b)
                after = tracemalloc.take_snapshot()
            finally:
                tracemalloc.stop()
            grown = [
                s
                for s in after.compare_to(before, "filename")
                if s.size_diff > 0
                and ("speech_gate" in str(s.traceback) or "dsp_math" in str(s.traceback))
            ]
            assert sum(s.size_diff for s in grown) < ALLOC_BUDGET_BYTES, [str(g) for g in grown[:3]]
        except Exception:
            raise
        finally:
            pass

    def test_process_core_source_has_no_forbidden_calls(self) -> None:
        """Static guard on m_process_core: no allocation helpers, locks, sleeps, file or print."""
        try:
            cls = H.s_NodeClass()
            src = inspect.getsource(cls.m_process_core)
            offenders = [f for f in FORBIDDEN if f in src]
            assert offenders == [], offenders
        except Exception:
            raise
        finally:
            pass

    def test_sample_ring_overflow_is_counted_not_blocking(self) -> None:
        """In ASYNC mode with a stopped worker the ring fills, drops newest and counts."""
        try:
            node_cls = H.s_NodeClass()
            mode = M13PlanLoader.s_Require(K.MODULE_NODES, "VadExecutionMode")
            node = node_cls(
                sample_rate=K.RATE,
                runner=ScriptedVadRunner(H.s_Flat(10, 0.9), K.HOP_20MS),
                execution_mode=mode.ASYNC_WORKER,
            )
            node.m_apply_parameter_batch(BASE)
            H.s_Run(node, H.s_Tone(2.0))
            assert H.s_Metric(node, K.TEL_DROPPED) > 0
        except Exception:
            raise
        finally:
            pass
