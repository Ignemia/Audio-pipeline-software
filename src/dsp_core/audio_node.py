"""Abstract AudioNode contract."""

import copy
import time
from abc import ABC, abstractmethod

import numpy as np

from src.dsp_core.dsp_base_constants import DspBaseConstants
from src.dsp_core.node_config_mode import NodeConfigMode
from src.dsp_core.node_fault_state import NodeFaultState
from src.dsp_core.node_implementation_status import NodeImplementationStatus
from src.dsp_core.node_telemetry import NodeTelemetry
from src.dsp_core.service_result import ServiceResult
from src.dsp_core.status_code import StatusCode


class AudioNode(ABC):
    """Base contract and lifecycle management for all DSP audio processing nodes."""

    def __init__(
        self,
        node_id: str,
        name: str,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        self._node_id: str = node_id
        self._name: str = name
        self._enabled: bool = True
        self._config_mode: NodeConfigMode = NodeConfigMode.BASIC
        self._sample_rate: int = sample_rate
        self._implementation_status: NodeImplementationStatus = implementation_status
        self._param_version: int = 0
        self._batch_depth: int = 0
        self._parameters: dict[str, object] = {}
        self._telemetry: NodeTelemetry = NodeTelemetry(node_id=node_id)
        self._fault: NodeFaultState = NodeFaultState()

    def get_node_id(self) -> str:
        """Return unique node instance identifier."""
        return self._node_id

    def get_name(self) -> str:
        """Return human-readable node name."""
        return self._name

    def get_implementation_status(self) -> NodeImplementationStatus:
        """Return implementation status classification for this node."""
        return self._implementation_status

    def is_implemented(self) -> bool:
        """Return True if this node has a real implemented DSP processor."""
        return self._implementation_status == NodeImplementationStatus.IMPLEMENTED

    def set_implementation_status(self, status: NodeImplementationStatus) -> bool:
        """Update node implementation status classification."""
        self._implementation_status = status
        self.bump_param_version()
        return True

    def get_param_version(self) -> int:
        """Return monotonic parameter/state version used for O(1) shadow clone sync."""
        return self._param_version

    def bump_param_version(self) -> int:
        """Increment and return parameter version counter after any observable mutation."""
        if self._batch_depth > 0:
            return self._param_version
        self._param_version += 1
        return self._param_version

    def apply_parameter_batch(
        self,
        params: dict[str, object],
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
    ) -> ServiceResult[bool]:
        """Atomically apply enabled, mode, and params with a single final _param_version bump.

        The whole batch is validated first (validate-then-commit): a rejected batch returns the
        first error in key order and leaves every parameter and all DSP state untouched.
        """
        validation = self.validate_parameter_batch(params)
        if validation.is_err():
            return validation
        self._batch_depth += 1
        try:
            if enabled is not None:
                self.set_enabled(enabled)
            if mode is not None:
                self.set_config_mode(mode)
            for key, val in params.items():
                res = self.set_parameter(key, val)
                if res.is_err():
                    return res
        finally:
            self._batch_depth = max(0, self._batch_depth - 1)
        if self._batch_depth == 0:
            self.bump_param_version()
        return ServiceResult.ok(True, "Parameter batch applied")

    def validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free check that set_parameter would accept this value.

        Nodes that can pre-validate override this with the exact validators and messages used by
        set_parameter. The default accepts everything (no schema to check against).
        """
        return ServiceResult.ok(
            True,
            DspBaseConstants.MSG_NO_SCHEMA.format(name=param_name, kind=type(value).__name__),
        )

    def validate_parameter_batch(self, params: dict[str, object]) -> ServiceResult[bool]:
        """Validate every key in order without mutating parameters or DSP state."""
        for key, val in params.items():
            res = self.validate_parameter(key, val)
            if res.is_err():
                return res
        return ServiceResult.ok(True, DspBaseConstants.MSG_BATCH_VALIDATED)

    def restore_parameter_snapshot(
        self,
        params: dict[str, object],
        enabled: bool,
        mode: NodeConfigMode,
    ) -> ServiceResult[bool]:
        """Restore parameter VALUES from a snapshot without clearing or resetting DSP state.

        Only keys whose value differs from the snapshot are re-applied, so engines whose
        parameters were never touched (delay lines, envelopes, adaptive filters) are not
        reconfigured. If derived values still differ afterwards, the full snapshot is re-applied.
        """
        for obsolete_key in list(self._parameters.keys()):
            if obsolete_key not in params:
                self._parameters.pop(obsolete_key, None)
        changed = {
            key: val
            for key, val in params.items()
            if key not in self._parameters or self._parameters[key] != val
        }
        enabled_delta = None if enabled == self._enabled else enabled
        mode_delta = None if mode == self._config_mode else mode
        res = self.apply_parameter_batch(changed, enabled=enabled_delta, mode=mode_delta)
        if res.is_ok() and self._parameters != params:
            res = self.apply_parameter_batch(params)
        if res.is_err():
            return res
        return ServiceResult.ok(True, DspBaseConstants.MSG_SNAPSHOT_RESTORED)

    def is_enabled(self) -> bool:
        """Return True if node is active in the signal path."""
        return self._enabled

    def set_enabled(self, enabled: bool) -> bool:
        """Enable or bypass the node."""
        self._enabled = enabled
        if not enabled:
            self._telemetry.set_bypassed(True)
        self.bump_param_version()
        return True

    def get_config_mode(self) -> NodeConfigMode:
        """Return active configuration mode (BASIC vs ADVANCED)."""
        return self._config_mode

    def set_config_mode(self, mode: NodeConfigMode) -> bool:
        """Set configuration mode for this specific node."""
        self._config_mode = mode
        self.bump_param_version()
        return True

    def get_sample_rate(self) -> int:
        """Return current processing sample rate in Hz."""
        return self._sample_rate

    def set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Update sample rate and reset internal state buffers if valid."""
        if (
            sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
            or sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
        ):
            return ServiceResult.err(
                f"Sample rate {sample_rate} Hz is outside supported range "
                f"[{DspBaseConstants.MIN_SAMPLE_RATE}, {DspBaseConstants.MAX_SAMPLE_RATE}]",
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        self._sample_rate = sample_rate
        self.reset()
        self.bump_param_version()
        return ServiceResult.ok(True, "Sample rate successfully updated")

    def get_parameter(self, param_name: str) -> ServiceResult[object]:
        """Retrieve the value of an existing node parameter."""
        if param_name in self._parameters:
            return ServiceResult.ok(self._parameters[param_name])
        return ServiceResult.err(
            f"Parameter '{param_name}' not found on node '{self._node_id}'",
            code=StatusCode.INVALID_PARAMETER,
        )

    def set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Set a parameter value and bump version."""
        self._parameters[param_name] = value
        self.bump_param_version()
        return ServiceResult.ok(True, f"Parameter '{param_name}' updated")

    def get_all_parameters(self) -> dict[str, object]:
        """Return a shallow copy of all stored parameters."""
        return dict(self._parameters)

    def clear_parameters(self) -> bool:
        """Clear all stored parameters before re-hydrating or resetting to defaults."""
        self._parameters.clear()
        self.bump_param_version()
        return True

    def create_audition_clone(self) -> "AudioNode":
        """Create an isolated shadow copy of this node for stateful Solo/Multi audition."""
        clone = copy.deepcopy(self)
        clone.reset()
        clone._param_version = self._param_version
        return clone

    def _clone_by_construction(self) -> "AudioNode":
        """Build a fresh instance of this class with the same identity, then copy configuration from
        self.
        """
        clone = type(self)(
            node_id=self._node_id,
            name=self._name,
            sample_rate=self._sample_rate,
            implementation_status=self._implementation_status,
        )
        clone.sync_from(self)
        return clone

    def sync_from(self, source: "AudioNode") -> bool:
        """Copy configuration, enabled state, and parameters in-place without wiping DSP memory."""
        if source.get_sample_rate() != self._sample_rate:
            self.set_sample_rate(source.get_sample_rate())
        source_params = source.get_all_parameters()
        for obsolete_key in list(self._parameters.keys()):
            if obsolete_key not in source_params:
                self._parameters.pop(obsolete_key, None)
        self.apply_parameter_batch(
            source_params,
            enabled=source.is_enabled(),
            mode=source.get_config_mode(),
        )
        self._implementation_status = source.get_implementation_status()
        self._param_version = source.get_param_version()
        return True

    def get_telemetry(self) -> NodeTelemetry:
        """Return telemetry container."""
        return self._telemetry

    def reset(self) -> bool:
        """Reset internal filter states and histories (base implementation clears telemetry timing
        and
        levels) and closes the fault circuit breaker.
        """
        self._fault.clear()
        self._telemetry.update_timing(0)
        self._telemetry.update_levels(
            DspBaseConstants.SILENCE_DBFS,
            DspBaseConstants.SILENCE_DBFS,
        )
        return True

    def process(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Template method for audio processing with timing benchmarks and zero-allocation bypass.
        """
        if not self._enabled:
            self._telemetry.set_bypassed(True)
            self._telemetry.update_timing(0)
            return audio_buffer

        if self._fault.is_bypassing(self._param_version):
            return self._contain_fault(audio_buffer)

        t_start: int = time.perf_counter_ns()
        try:
            processed: np.ndarray = self._process_core(audio_buffer)
        except Exception as exc:
            self._fault.record_failure(exc, self._param_version)
            return self._contain_fault(audio_buffer)
        t_elapsed: int = time.perf_counter_ns() - t_start

        self._fault.record_success()
        self._telemetry.set_bypassed(False)
        self._telemetry.update_timing(t_elapsed)
        return processed

    def get_fault_state(self) -> NodeFaultState:
        """Return the circuit-breaker state that contains this node's process exceptions."""
        return self._fault

    def _contain_fault(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Report a faulted block as bypassed and return the fail-over output for it."""
        self._telemetry.set_bypassed(True)
        self._telemetry.update_timing(0)
        return self._fault_fallback(audio_buffer)

    def _fault_fallback(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Output used when this node faults. Default is fail-open: pass the input through.

        Protective nodes (e.g. the peak limiter) override this with a fail-safe output.
        """
        return audio_buffer

    @abstractmethod
    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Subclass core processing logic. Must return processed numpy array."""
        ...
