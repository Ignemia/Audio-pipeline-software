"""Errors of the DSP worker: blocks it dropped, plus the failures the nodes contained."""

import time

from src.audio.audio_engine_constants import AudioEngineConstants
from src.dsp_core import DspErrorText, NodeFaultConstants
from src.dsp_graph import AudioPipelineService, PipelineFaultSummary


class DspErrorTracker:
    """Counts dropped blocks and names the latest error of a node or of the worker."""

    def __init__(self, pipeline: AudioPipelineService) -> None:
        """Bind the pipeline whose nodes report their own failures."""
        try:
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_dropped_blocks: int = 0
            self.__m_dropped_in_a_row: int = 0
            self.__m_last_error: str = NodeFaultConstants.NO_ERROR_TEXT
            self.__m_last_error_ns: int = NodeFaultConstants.NEVER_NS
        except Exception as exc:
            raise RuntimeError(f"Failed initializing DspErrorTracker: {exc}") from exc
        finally:
            pass

    def m_record(self, exc: Exception) -> bool:
        """Count a block dropped by an exception no node contained."""
        try:
            self.__m_dropped_blocks += 1
            self.__m_dropped_in_a_row += 1
            self.__m_last_error = DspErrorText.s_Format(exc)
            self.__m_last_error_ns = time.monotonic_ns()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_note_good_block(self) -> bool:
        """Note that a block went through, which ends a row of dropped ones."""
        try:
            self.__m_dropped_in_a_row = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_health(self) -> dict[str, object]:
        """Return the dsp_health part of GET /api/state."""
        try:
            return self.__m_describe_health(self.__m_pipeline.m_build_fault_summary())
        except Exception:
            return self.__m_describe_health(PipelineFaultSummary([]))
        finally:
            pass

    def __m_describe_health(self, summary: PipelineFaultSummary) -> dict[str, object]:
        """Join the dropped blocks with the failures of the nodes."""
        dropped_in_a_row = self.__m_dropped_in_a_row
        try:
            degraded = (
                dropped_in_a_row > 0
                or len(summary.m_get_bypassed_ids()) > 0
                or len(summary.m_get_failing_ids()) > 0
            )
            return {
                AudioEngineConstants.KEY_DEGRADED: degraded,
                AudioEngineConstants.KEY_CONSECUTIVE: dropped_in_a_row,
                AudioEngineConstants.KEY_BYPASSED_NODES: list(summary.m_get_bypassed_ids()),
                AudioEngineConstants.KEY_FAILING_NODES: list(summary.m_get_failing_ids()),
                AudioEngineConstants.KEY_FAULTED_NODES: list(summary.m_get_faulted_nodes()),
            }
        except Exception:
            return {
                AudioEngineConstants.KEY_DEGRADED: True,
                AudioEngineConstants.KEY_CONSECUTIVE: dropped_in_a_row,
                AudioEngineConstants.KEY_BYPASSED_NODES: [],
                AudioEngineConstants.KEY_FAILING_NODES: [],
                AudioEngineConstants.KEY_FAULTED_NODES: [],
            }
        finally:
            pass

    def m_get_count(self) -> int:
        """Return contained node failures plus whole blocks dropped by escaped exceptions."""
        try:
            return (
                self.__m_dropped_blocks
                + self.__m_pipeline.m_build_fault_summary().m_get_total_failures()
            )
        except Exception as exc:  # the own count alone would hide the failed nodes
            raise RuntimeError(f"DSP error count unavailable: {exc}") from exc
        finally:
            pass

    def m_get_last(self) -> str:
        """Return the most recent error (node or worker) as one bounded line."""
        try:
            summary = self.__m_pipeline.m_build_fault_summary()
            if summary.m_get_last_error_ns() > self.__m_last_error_ns:
                return summary.m_get_last_error()
            return self.__m_last_error
        except Exception:
            return self.__m_last_error
        finally:
            pass
