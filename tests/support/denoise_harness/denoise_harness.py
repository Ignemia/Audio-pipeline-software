"""Builders and drivers for DenoiseNode tests (shared node setup)."""

from typing import Any

import numpy as np

from src.dsp_inference import GpuSchedulingPriority
from src.dsp_nodes.denoise import DenoiseNode, DenoiseParamKeys, DenoiseSpeedCheck
from tests.support.block_runner import BlockRunner
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory
from tests.support.tone_generator import ToneGenerator


class DenoiseHarness:
    """DenoiseNode over a scripted factory; synchronous until m_start_async_worker()."""

    RATE: int = 48000
    HOP: int = 480
    WET_ONLY_DB: float = 60.0

    @staticmethod
    def s_Parts(factory: FakeDenoiseEngineFactory) -> dict[str, Any]:
        """Return the node arguments that replace the planner, the factory and the paced timer."""
        try:
            return {
                "engine_factory": factory,
                "engine_planner": factory,
                "speed_check": DenoiseSpeedCheck(is_paced=False),
            }
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Make(
        factory: FakeDenoiseEngineFactory,
        params: dict[str, object] | None = None,
        rate: int = RATE,
        gpu_priority: GpuSchedulingPriority | None = None,
    ) -> Any:
        """Build a node, apply params, and load its engine when the factory has one."""
        try:
            node = DenoiseNode(
                sample_rate=rate, gpu_priority=gpu_priority, **DenoiseHarness.s_Parts(factory)
            )
            applied = node.m_apply_parameter_batch(
                {DenoiseParamKeys.LIMIT: DenoiseHarness.WET_ONLY_DB, **(params or {})}
            )
            assert applied.m_is_ok(), applied.m_get_message()
            loaded = node.m_load_engine()
            assert loaded.m_is_ok() == (factory.m_engine is not None), loaded.m_get_message()
            if factory.m_engine is not None:
                factory.m_engine.m_hops = 0  # the speed check at startup does not count
                factory.m_engine.m_entered.clear()
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Run(node: Any, signal: np.ndarray, block: int) -> np.ndarray:
        """Process signal block by block and return the concatenated output."""
        try:
            return BlockRunner.s_Run(node.m_process, signal, block)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_ErrorDb(actual: np.ndarray, expected: np.ndarray) -> float:
        """Return the error level relative to the expected signal."""
        try:
            error = float(np.mean((actual.astype(np.float64) - expected) ** 2))
            reference = float(np.mean(expected.astype(np.float64) ** 2))
            return 10.0 * float(np.log10(max(error, 1e-20) / max(reference, 1e-20)))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Tone(seconds: float, hz: float = 100.0, amp: float = 0.5, rate: int = RATE) -> np.ndarray:
        """Return a sine whose own steps are far below the click threshold."""
        try:
            return ToneGenerator.s_Sine(hz, int(seconds * rate), rate, amp).astype(np.float32)
        except Exception:
            raise
        finally:
            pass
