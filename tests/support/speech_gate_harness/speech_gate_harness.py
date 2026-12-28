"""Builders and drivers for SpeechGateNode tests (single place to adapt to the final API)."""

from typing import Any

import numpy as np

from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants


class SpeechGateHarness:
    """Assumed contract: SpeechGateNode(sample_rate, runner, execution_mode) - plan section 3."""

    @staticmethod
    def s_NodeClass() -> Any:
        """Return SpeechGateNode or skip."""
        try:
            return M13PlanLoader.s_Require(SpeechGateTestConstants.MODULE_NODES, "SpeechGateNode")
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Make(
        runner: Any, params: dict[str, Any] | None = None, rate: int = SpeechGateTestConstants.RATE
    ) -> Any:
        """Build a SYNCHRONOUS node around runner and apply params (asserts they commit)."""
        try:
            node_cls = SpeechGateHarness.s_NodeClass()
            mode_cls = M13PlanLoader.s_Require(
                SpeechGateTestConstants.MODULE_NODES, "VadExecutionMode"
            )
            node = node_cls(sample_rate=rate, runner=runner, execution_mode=mode_cls.SYNCHRONOUS)
            if params:
                res = node.m_apply_parameter_batch(params)
                assert res.m_is_ok(), res.m_get_message()
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Run(
        node: Any, signal: np.ndarray, block: int = SpeechGateTestConstants.BLOCK
    ) -> np.ndarray:
        """Process signal block by block and return the concatenated (copied) output."""
        try:
            out = np.zeros_like(signal)
            for start in range(0, signal.shape[0], block):
                chunk = np.ascontiguousarray(signal[start : start + block])
                out[start : start + chunk.shape[0]] = node.m_process(chunk)
            return out
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Metric(node: Any, key: str) -> Any:
        """Read one custom telemetry metric."""
        try:
            return node.m_get_telemetry().m_to_dict()["custom_metrics"][key]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Tone(
        seconds: float,
        rate: int = SpeechGateTestConstants.RATE,
        amp: float = 0.3,
        hz: float = 220.0,
    ) -> np.ndarray:
        """Constant-amplitude sine used as a gain probe (content is irrelevant to scripted."""
        try:
            t = np.arange(int(seconds * rate), dtype=np.float64) / rate
            return (amp * np.sin(2.0 * np.pi * hz * t)).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Flat(hops: int, p: float) -> np.ndarray:
        """Constant-probability script of length hops."""
        try:
            return np.full(hops, p, dtype=np.float32)
        except Exception:
            raise
        finally:
            pass
