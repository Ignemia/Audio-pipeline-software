"""Builders and drivers for SpeechGateNode tests (shared node setup)."""

from typing import Any

import numpy as np
import pytest

from src.dsp_core import ServiceResult
from src.dsp_nodes.speech_gate import SpeechGateNode, VadInferenceWorker
from tests.support.block_runner import BlockRunner
from tests.support.speech_gate_test_constants import SpeechGateTestConstants
from tests.support.tone_generator import ToneGenerator


class SpeechGateHarness:
    """Builds SpeechGateNode(sample_rate, runner) and drives it."""

    @staticmethod
    def s_Make(
        runner: Any, params: dict[str, Any] | None = None, rate: int = SpeechGateTestConstants.RATE
    ) -> Any:
        """Build a node around runner and apply params (asserts they commit)."""
        try:
            node = SpeechGateNode(sample_rate=rate, runner=runner)
            if params:
                res = node.m_apply_parameter_batch(params)
                assert res.m_is_ok(), res.m_get_message()
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_UseWorkerWithoutThread(monkeypatch: pytest.MonkeyPatch, node: Any) -> bool:
        """Switch node to its worker but start no thread, so that only the audio side runs."""
        try:
            with monkeypatch.context() as patched:
                started = ServiceResult.s_Ok(True, "no thread")
                patched.setattr(VadInferenceWorker, "m_start", lambda _worker: started)
                assert node.m_start_async_worker().m_is_ok()
            return True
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
            return BlockRunner.s_Run(node.m_process, signal, block)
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
        """Constant-amplitude sine used as a gain probe (a scripted runner ignores the content)."""
        try:
            return ToneGenerator.s_Sine(hz, int(seconds * rate), rate, amp).astype(np.float32)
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
