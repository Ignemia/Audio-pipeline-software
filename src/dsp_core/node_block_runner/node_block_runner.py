"""Runs one block of an AudioNode: bypass, re-arm, timing and fault containment."""

import time
from typing import TYPE_CHECKING

import numpy as np

from src.dsp_core.audio_node_constants import AudioNodeConstants
from src.dsp_core.dsp_log import DspLog
from src.dsp_core.enums import BypassAction, DspEventCode
from src.dsp_core.hard_bypass_switch import HardBypassSwitch
from src.dsp_core.i_bypass_transition import IBypassTransition
from src.dsp_core.i_latency_reporting_node import ILatencyReportingNode
from src.dsp_core.node_fault_state import NodeFaultState

if TYPE_CHECKING:
    from src.dsp_core.audio_node.audio_node import AudioNode


class NodeBlockRunner:
    """Owns the circuit breaker and the bypass strategy of one node.

    The node is given with every block, so a runner holds no reference back to its owner.
    """

    def __init__(self) -> None:
        """Start with a closed breaker and a bypass that switches hard."""
        try:
            self.__m_fault: NodeFaultState = NodeFaultState()
            self.__m_bypass: IBypassTransition = HardBypassSwitch()
            self.__m_is_dry_start_wanted: bool = False
            self.__m_is_dry_start_due: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize NodeBlockRunner") from exc
        finally:
            pass

    def m_get_fault_state(self) -> NodeFaultState:
        """Return the circuit breaker."""
        try:
            return self.__m_fault
        except Exception:
            return NodeFaultState()
        finally:
            pass

    def m_install_transition(self, transition: IBypassTransition, sample_rate: int) -> bool:
        """Replace the bypass strategy; one that does not take the sample rate is refused."""
        try:
            if transition is None or not transition.m_configure(sample_rate):
                return False
            self.__m_bypass = transition
            return True
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, sample_rate: int) -> bool:
        """Adapt the bypass strategy to a new sample rate."""
        try:
            return self.__m_bypass.m_configure(sample_rate)
        except Exception:
            return False
        finally:
            pass

    def m_force_resume(self) -> bool:
        """Treat the next block as the first after a bypass."""
        try:
            return self.__m_bypass.m_force_resume()
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Close the breaker and forget the bypass history."""
        try:
            self.__m_fault.m_clear()
            self.__m_bypass.m_reset()
            self.__m_is_dry_start_due = self.__m_is_dry_start_wanted
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_dry_start(self, is_wanted: bool) -> bool:
        """Choose what a node with a delay plays first when new or reset: its input, or silence."""
        try:
            self.__m_is_dry_start_wanted = is_wanted
            self.__m_is_dry_start_due = is_wanted
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_finish_first_block(
        self, node: "AudioNode", dry: np.ndarray, processed: np.ndarray
    ) -> np.ndarray:
        """Dry start: play the input of a node with a delay and resume with the next block.

        Not before the first block has run: AI Denoise knows its delay only then.
        """
        try:
            if self.c_DelaySamples(node) <= 0 or not self.__m_bypass.m_force_resume():
                return processed
            return dry
        except Exception:
            return processed
        finally:
            pass

    def m_run(self, node: "AudioNode", audio_buffer: np.ndarray) -> np.ndarray:
        """Return the output of node for one block and keep its telemetry up to date."""
        try:
            enabled: bool = node.m_enabled
            is_dry_start = self.__m_is_dry_start_due
            self.__m_is_dry_start_due = False
            action: BypassAction = self.__m_bypass.m_begin_block(enabled)
            if action == BypassAction.PASSTHROUGH:
                node.m_telemetry.m_set_bypassed(True)
                node.m_telemetry.m_update_timing(0)
                return self.__m_bypass.m_pass(audio_buffer)
            is_rearmed = self.__m_fault.m_rearm_if_changed(node.m_get_param_version())
            if self.__m_fault.m_is_tripped():
                return self.__m_contain_fault(node, audio_buffer)
            t_start: int = time.perf_counter_ns()
            if action == BypassAction.RESUME:
                self.__m_bypass.m_start_warmup(node.m_prepare_resume())
            elif is_rearmed:
                warmup = node.m_resume_after_fault()
                if warmup != AudioNodeConstants.RESUME_SEAMLESS:
                    self.__m_bypass.m_start_warmup(warmup)
            wet: np.ndarray = node.m_process_core(audio_buffer)
            processed: np.ndarray = self.__m_bypass.m_finish_block(audio_buffer, wet)
            if is_dry_start:
                processed = self.__m_finish_first_block(node, audio_buffer, processed)
            t_elapsed: int = time.perf_counter_ns() - t_start
            self.__m_fault.m_record_success()
            node.m_telemetry.m_set_bypassed(not enabled)
            node.m_telemetry.m_update_timing(t_elapsed)
            return processed
        except Exception as exc:
            tripped = self.__m_fault.m_record_failure(exc, node.m_get_param_version())
            failures = float(self.__m_fault.m_get_total_failures())
            DspLog.s_RtException(node.m_log_slot, exc, failures)
            if tripped:
                consecutive = float(self.__m_fault.m_get_consecutive_failures())
                DspLog.s_RtEvent(DspEventCode.NODE_TRIPPED, node.m_log_slot, consecutive)
            return self.__m_contain_fault(node, audio_buffer)
        finally:
            pass

    @staticmethod
    def c_DelaySamples(node: "AudioNode") -> int:
        """Return how far the output of node is behind its input; 0 for a node without a delay."""
        try:
            return node.m_get_latency_samples() if isinstance(node, ILatencyReportingNode) else 0
        except Exception:
            return 0
        finally:
            pass

    def __m_contain_fault(self, node: "AudioNode", audio_buffer: np.ndarray) -> np.ndarray:
        """Report a faulted block as bypassed, end any transition, return the fail-over output."""
        try:
            node.m_telemetry.m_set_bypassed(True)
            node.m_telemetry.m_update_timing(0)
            delay = self.c_DelaySamples(node)
            return self.__m_bypass.m_cover_fault(audio_buffer, delay, node.m_fault_fallback)
        except Exception:
            return audio_buffer
        finally:
            pass
