"""Abstract AudioNode contract."""

import time
from abc import ABC, abstractmethod

import numpy as np

from src.dsp_core.audio_node.utils import Params_Prune_Obsolete, Params_Restore_Snapshot
from src.dsp_core.audio_node_constants import AudioNodeConstants
from src.dsp_core.dsp_base_constants import DspBaseConstants
from src.dsp_core.dsp_log import DspLog
from src.dsp_core.enums import (
    BypassAction,
    DspEventCode,
    NodeConfigMode,
    NodeImplementationStatus,
    StatusCode,
)
from src.dsp_core.hard_bypass_switch import HardBypassSwitch
from src.dsp_core.i_bypass_transition import IBypassTransition
from src.dsp_core.node_fault_state import NodeFaultState
from src.dsp_core.node_telemetry import NodeTelemetry
from src.dsp_core.service_result import ServiceResult


class AudioNode(ABC):
    """Base contract and lifecycle management for all DSP audio processing nodes."""

    def __init__(
        self,
        node_id: str,
        name: str,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        """Initialize node identity, defaults, telemetry, and circuit-breaker state."""
        try:
            self.m_node_id: str = node_id
            self.m_name: str = name
            self.m_enabled: bool = True
            self.m_config_mode: NodeConfigMode = NodeConfigMode.BASIC
            self.m_sample_rate: int = sample_rate
            self.m_implementation_status: NodeImplementationStatus = implementation_status
            self.m_param_version: int = 0
            self.__m_batch_depth: int = 0
            self.m_parameters: dict[str, object] = {}
            self.m_telemetry: NodeTelemetry = NodeTelemetry(node_id=node_id)
            self.__m_fault: NodeFaultState = NodeFaultState()
            self.__m_bypass: IBypassTransition = HardBypassSwitch()
            self.m_log_slot: int = DspLog.s_RegisterComponent(node_id)
        except Exception as exc:
            raise ValueError(f"Failed to initialize AudioNode '{node_id}'") from exc
        finally:
            pass

    def m_get_node_id(self) -> str:
        """Return unique node instance identifier."""
        try:
            return self.m_node_id
        except Exception:
            return ""
        finally:
            pass

    def m_get_name(self) -> str:
        """Return human-readable node name."""
        try:
            return self.m_name
        except Exception:
            return ""
        finally:
            pass

    def m_get_implementation_status(self) -> NodeImplementationStatus:
        """Return implementation status classification for this node."""
        try:
            return self.m_implementation_status
        except Exception:
            return NodeImplementationStatus.PASSTHROUGH_STUB
        finally:
            pass

    def m_is_implemented(self) -> bool:
        """Return True if this node has a real implemented DSP processor."""
        try:
            return self.m_implementation_status == NodeImplementationStatus.IMPLEMENTED
        except Exception:
            return False
        finally:
            pass

    def m_get_param_version(self) -> int:
        """Return monotonic parameter version used for O(1) shadow clone sync."""
        try:
            return self.m_param_version
        except Exception:
            return 0
        finally:
            pass

    def m_bump_param_version(self) -> int:
        """Increment and return parameter version counter after any observable mutation."""
        try:
            if self.__m_batch_depth > 0:
                return self.m_param_version
            self.m_param_version += 1
            self.m_on_parameters_changed()
            return self.m_param_version
        except Exception:
            return self.m_param_version
        finally:
            pass

    def m_on_parameters_changed(self) -> bool:
        """Hook: called once after one change or a whole batch; True if work was started."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_apply_parameter_batch(
        self,
        params: dict[str, object],
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
    ) -> ServiceResult[bool]:
        """Atomically apply enabled, mode, and params with a single final version bump."""
        entered_batch: bool = False
        try:
            validation = self.m_validate_parameter_batch(params)
            if validation.m_is_err():
                return validation
            self.__m_batch_depth += 1
            entered_batch = True
            if enabled is not None and not self.m_set_enabled(enabled):
                return ServiceResult.s_Err(AudioNodeConstants.MSG_ENABLE_REFUSED, data=False)
            if mode is not None and not self.m_set_config_mode(mode):
                return ServiceResult.s_Err(AudioNodeConstants.MSG_MODE_REFUSED, data=False)
            for key, val in params.items():
                res = self.m_set_parameter(key, val)
                if res.m_is_err():
                    return res
            return ServiceResult.s_Ok(True, AudioNodeConstants.MSG_BATCH_APPLIED)
        except Exception as exc:
            message = AudioNodeConstants.MSG_BATCH_FAILED.format(error=exc)
            return ServiceResult.s_Err(message, StatusCode.ERROR, False)
        finally:
            if entered_batch:
                self.__m_batch_depth = max(0, self.__m_batch_depth - 1)
                if self.__m_batch_depth == 0:
                    self.m_bump_param_version()

    def m_restore_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Apply a saved value; a node may keep a choice that is unavailable on this machine."""
        try:
            return self.m_set_parameter(param_name, value)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free check that m_set_parameter would accept this value."""
        try:
            msg = AudioNodeConstants.MSG_NO_SCHEMA.format(
                name=param_name,
                kind=type(value).__name__,
            )
            return ServiceResult.s_Ok(True, msg)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_validate_parameter_batch(self, params: dict[str, object]) -> ServiceResult[bool]:
        """Validate every key in order without mutating parameters or DSP state."""
        try:
            if params is None:
                return ServiceResult.s_Err(
                    AudioNodeConstants.MSG_PARAMS_NONE, StatusCode.INVALID_PARAMETER
                )
            for key, val in params.items():
                res = self.m_validate_parameter(key, val)
                if res.m_is_err():
                    return res
            return ServiceResult.s_Ok(True, AudioNodeConstants.MSG_BATCH_VALIDATED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_restore_parameter_snapshot(
        self,
        params: dict[str, object],
        enabled: bool,
        mode: NodeConfigMode,
    ) -> ServiceResult[bool]:
        """Restore parameter values from snapshot without clearing DSP state."""
        try:
            return Params_Restore_Snapshot(self, params, enabled, mode)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_is_enabled(self) -> bool:
        """Return True if node is active in the signal path."""
        try:
            return self.m_enabled
        except Exception:
            return False
        finally:
            pass

    def m_set_enabled(self, enabled: bool) -> bool:
        """Enable or bypass the node."""
        try:
            self.m_enabled = enabled
            if not enabled:
                self.m_telemetry.m_set_bypassed(True)
            self.m_bump_param_version()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_install_bypass_transition(self, transition: IBypassTransition) -> bool:
        """Replace the bypass strategy (call from the constructor, after super().__init__)."""
        try:
            if transition is None or not transition.m_configure(self.m_sample_rate):
                return False
            self.__m_bypass = transition
            return True
        except Exception:
            return False
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Clear audio from before a bypass, keep learned state; return warm-up samples."""
        try:
            return 0
        except Exception:
            return 0
        finally:
            pass

    def m_resume_after_gap(self) -> bool:
        """The graph did not call this node for a while: next block resumes as after a bypass."""
        try:
            return self.__m_bypass.m_force_resume()
        except Exception:
            return False
        finally:
            pass

    def m_get_config_mode(self) -> NodeConfigMode:
        """Return active configuration mode (BASIC vs ADVANCED)."""
        try:
            return self.m_config_mode
        except Exception:
            return NodeConfigMode.BASIC
        finally:
            pass

    def m_set_config_mode(self, mode: NodeConfigMode) -> bool:
        """Set configuration mode for this specific node."""
        try:
            self.m_config_mode = mode
            self.m_bump_param_version()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_sample_rate(self) -> int:
        """Return current processing sample rate in Hz."""
        try:
            return self.m_sample_rate
        except Exception:
            return DspBaseConstants.DEFAULT_SAMPLE_RATE
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Update sample rate and reset internal state buffers if valid."""
        try:
            if (
                sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
                or sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
            ):
                return ServiceResult.s_Err(
                    AudioNodeConstants.MSG_SAMPLE_RATE_OUT_OF_RANGE.format(rate=sample_rate),
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self.m_sample_rate = sample_rate
            cleared = self.m_reset()
            configured = self.__m_bypass.m_configure(sample_rate)
            self.m_bump_param_version()
            if not (cleared and configured):
                return ServiceResult.s_Err(AudioNodeConstants.MSG_RESET_FAILED, data=False)
            return ServiceResult.s_Ok(True, AudioNodeConstants.MSG_SAMPLE_RATE_UPDATED)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_get_parameter(self, param_name: str) -> ServiceResult[object]:
        """Retrieve the value of an existing node parameter."""
        try:
            if param_name in self.m_parameters:
                return ServiceResult.s_Ok(self.m_parameters[param_name])
            return ServiceResult.s_Err(
                AudioNodeConstants.MSG_PARAMETER_NOT_FOUND.format(
                    name=param_name, node_id=self.m_node_id
                ),
                code=StatusCode.INVALID_PARAMETER,
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Set a parameter value and bump version."""
        try:
            self.m_parameters[param_name] = value
            self.m_bump_param_version()
            message = AudioNodeConstants.MSG_PARAMETER_UPDATED.format(name=param_name)
            return ServiceResult.s_Ok(True, message)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_get_all_parameters(self) -> dict[str, object]:
        """Return a shallow copy of all stored parameters."""
        try:
            return dict(self.m_parameters)
        except Exception:
            return {}
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Clear all stored parameters before re-hydrating or resetting to defaults."""
        try:
            self.m_parameters.clear()
            self.m_bump_param_version()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_create_audition_clone(self) -> "AudioNode":
        """Create an isolated shadow copy of this node for stateful Solo/Multi audition."""
        try:
            return self.m_clone_by_construction()
        except Exception as exc:
            raise RuntimeError(f"Failed to clone node '{self.m_node_id}'") from exc
        finally:
            pass

    def m_clone_by_construction(self) -> "AudioNode":
        """Build a fresh instance of this class and copy configuration from self."""
        try:
            clone = type(self)(
                node_id=self.m_node_id,
                name=self.m_name,
                sample_rate=self.m_sample_rate,
                implementation_status=self.m_implementation_status,
            )
            clone.m_sync_from(self)
            return clone
        except Exception as exc:
            raise RuntimeError(f"Failed to construct clone for '{self.m_node_id}'") from exc
        finally:
            pass

    def m_sync_from(self, source: "AudioNode") -> bool:
        """Copy configuration, enabled state, and parameters without wiping DSP memory."""
        try:
            if source is None:
                return False
            if source.m_get_sample_rate() != self.m_sample_rate:
                self.m_set_sample_rate(source.m_get_sample_rate())
            source_params = source.m_get_all_parameters()
            Params_Prune_Obsolete(self.m_parameters, source_params)
            self.m_apply_parameter_batch(
                source_params,
                enabled=source.m_is_enabled(),
                mode=source.m_get_config_mode(),
            )
            self.m_implementation_status = source.m_get_implementation_status()
            self.m_param_version = source.m_get_param_version()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_telemetry(self) -> NodeTelemetry:
        """Return telemetry container."""
        try:
            return self.m_telemetry
        except Exception:
            return NodeTelemetry(self.m_node_id)
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset internal filter states and histories and close the fault circuit breaker."""
        try:
            self.__m_fault.m_clear()
            self.__m_bypass.m_reset()
            self.m_telemetry.m_update_timing(0)
            self.m_telemetry.m_update_levels(
                DspBaseConstants.SILENCE_DBFS,
                DspBaseConstants.SILENCE_DBFS,
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_process(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Template method: bypass decision, timed processing, transition, telemetry."""
        try:
            enabled: bool = self.m_enabled
            action: BypassAction = self.__m_bypass.m_begin_block(enabled)
            if action == BypassAction.PASSTHROUGH:
                self.m_telemetry.m_set_bypassed(True)
                self.m_telemetry.m_update_timing(0)
                return audio_buffer
            self.__m_fault.m_rearm_if_changed(self.m_param_version)
            if self.__m_fault.m_is_tripped():
                return self.m_contain_fault(audio_buffer)
            t_start: int = time.perf_counter_ns()
            if action == BypassAction.RESUME:
                self.__m_bypass.m_start_warmup(self.m_prepare_resume())
            wet: np.ndarray = self.m_process_core(audio_buffer)
            processed: np.ndarray = self.__m_bypass.m_finish_block(audio_buffer, wet)
            t_elapsed: int = time.perf_counter_ns() - t_start
            self.__m_fault.m_record_success()
            self.m_telemetry.m_set_bypassed(not enabled)
            self.m_telemetry.m_update_timing(t_elapsed)
            return processed
        except Exception as exc:
            tripped = self.__m_fault.m_record_failure(exc, self.m_param_version)
            failures = float(self.__m_fault.m_get_total_failures())
            DspLog.s_RtException(self.m_log_slot, exc, failures)
            if tripped:
                consecutive = float(self.__m_fault.m_get_consecutive_failures())
                DspLog.s_RtEvent(DspEventCode.NODE_TRIPPED, self.m_log_slot, consecutive)
            return self.m_contain_fault(audio_buffer)
        finally:
            pass

    def m_get_fault_state(self) -> NodeFaultState:
        """Return the circuit-breaker state containing process exceptions."""
        try:
            return self.__m_fault
        except Exception:
            return NodeFaultState()
        finally:
            pass

    def m_contain_fault(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Report a faulted block as bypassed, end any transition, return the fail-over output."""
        try:
            self.__m_bypass.m_reset()
            self.m_telemetry.m_set_bypassed(True)
            self.m_telemetry.m_update_timing(0)
            return self.m_fault_fallback(audio_buffer)
        except Exception:
            return audio_buffer
        finally:
            pass

    def m_fault_fallback(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Output used when this node faults (default fail-open passthrough)."""
        try:
            return audio_buffer
        except Exception:
            return audio_buffer
        finally:
            pass

    @abstractmethod
    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Subclass core processing logic. Must return processed numpy array."""
        ...
