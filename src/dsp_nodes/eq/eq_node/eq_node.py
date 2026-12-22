# ruff: noqa: ARG002, ARG004  (M14 contract skeleton; removed with the implementation)
"""Visual equalizer node (Task 14-001)."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    IAsyncWorkerNode,
    IResponseCurveNode,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_nodes.eq.eq_constants import EqConstants


class EqNode(AudioNode, IAsyncWorkerNode, IResponseCurveNode):
    """Visual equalizer node (Task 14-001)."""

    def __init__(
        self,
        node_id: str = NodeIds.EQ,
        name: str = EqConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        """Build the node."""
        try:
            super().__init__(
                node_id=node_id,
                name=name,
                sample_rate=sample_rate,
                implementation_status=implementation_status,
            )
        except Exception as exc:
            raise RuntimeError(f"Failed initializing EqNode: {exc}") from exc
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free validation."""
        try:
            return ServiceResult.s_Err("EQ node is not built", StatusCode.ERROR, False)
        except Exception:
            return ServiceResult.s_Err("EQ node is not built", StatusCode.ERROR, False)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate, store and redesign."""
        try:
            return ServiceResult.s_Err("EQ node is not built", StatusCode.ERROR, False)
        except Exception:
            return ServiceResult.s_Err("EQ node is not built", StatusCode.ERROR, False)
        finally:
            pass

    def m_get_response_curve(self) -> ServiceResult[dict[str, object]]:
        """Report the target and actual response."""
        try:
            return ServiceResult.s_Err("EQ response is not built", StatusCode.ERROR)
        except Exception:
            return ServiceResult.s_Err("EQ response is not built", StatusCode.ERROR)
        finally:
            pass

    def m_start_async_worker(self) -> ServiceResult[bool]:
        """Start the design thread."""
        try:
            return ServiceResult.s_Err("EQ node is not built", StatusCode.ERROR, False)
        except Exception:
            return ServiceResult.s_Err("EQ node is not built", StatusCode.ERROR, False)
        finally:
            pass

    def m_stop_async_worker(self) -> ServiceResult[bool]:
        """Stop the design thread."""
        try:
            return ServiceResult.s_Err("EQ node is not built", StatusCode.ERROR, False)
        except Exception:
            return ServiceResult.s_Err("EQ node is not built", StatusCode.ERROR, False)
        finally:
            pass

    def m_is_async_worker_running(self) -> bool:
        """Return True while the thread runs."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Create an audition copy."""
        try:
            return self.m_clone_by_construction()
        except Exception:
            return self
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Filter one block."""
        try:
            return np.full_like(audio_buffer, np.nan)
        except Exception:
            return audio_buffer
        finally:
            pass
