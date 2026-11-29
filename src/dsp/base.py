"""Base contracts, status containers, and abstract AudioNode definitions for ResonantAudio."""

from abc import ABC, abstractmethod
import copy
from enum import Enum
import time
from typing import Generic, TypeVar
import numpy as np

T = TypeVar("T")


class StatusCode(Enum):
    """Operation status codes mirroring Rust's Result/Error semantics."""

    OK = "OK"
    ERROR = "ERROR"
    WARNING = "WARNING"
    INVALID_PARAMETER = "INVALID_PARAMETER"
    BYPASSED = "BYPASSED"


class NodeConfigMode(Enum):
    """Operational mode tier for nodes and workstation state."""

    BASIC = "basic"
    ADVANCED = "adv"


class NodeImplementationStatus(Enum):
    """Implementation maturity of a node used for test-environment gating."""

    IMPLEMENTED = "implemented"
    PASSTHROUGH_STUB = "passthrough_stub"


class DspBaseConstants:
    """Centralized repository of default DSP audio settings and conversion factors."""

    DEFAULT_SAMPLE_RATE: int = 48000
    MIN_SAMPLE_RATE: int = 8000
    MAX_SAMPLE_RATE: int = 192000
    DEFAULT_BUFFER_SIZE: int = 128
    NS_PER_US: float = 1000.0
    NS_PER_MS: float = 1_000_000.0
    SILENCE_DBFS: float = -120.0


class TelemetryKeys:
    """Encapsulated string identifiers for telemetry serialization."""

    NODE_ID: str = "node_id"
    EXECUTION_TIME_NS: str = "execution_time_ns"
    EXECUTION_TIME_US: str = "execution_time_us"
    EXECUTION_TIME_MS: str = "execution_time_ms"
    PEAK_DBFS: str = "peak_dbfs"
    RMS_DBFS: str = "rms_dbfs"
    IS_BYPASSED: str = "is_bypassed"
    CUSTOM_METRICS: str = "custom_metrics"


class ServiceResult(Generic[T]):
    """Encapsulates operation outcome, payload, message, and status code (Rust Result parity)."""

    def __init__(
        self,
        success: bool,
        code: StatusCode,
        message: str,
        data: T | None = None,
    ) -> None:
        self._success: bool = success
        self._code: StatusCode = code
        self._message: str = message
        self._data: T | None = data

    @classmethod
    def ok(cls, data: T, message: str = "") -> "ServiceResult[T]":
        """Factory for successful service operations."""
        return cls(success=True, code=StatusCode.OK, message=message, data=data)

    @classmethod
    def err(
        cls,
        message: str,
        code: StatusCode = StatusCode.ERROR,
        data: T | None = None,
    ) -> "ServiceResult[T]":
        """Factory for failed service operations."""
        return cls(success=False, code=code, message=message, data=data)

    def is_ok(self) -> bool:
        """Return True if operation succeeded."""
        return self._success

    def is_err(self) -> bool:
        """Return True if operation failed."""
        return not self._success

    def get_data(self) -> T | None:
        """Return encapsulated payload or None."""
        return self._data

    def get_message(self) -> str:
        """Return result message or error description."""
        return self._message

    def get_code(self) -> StatusCode:
        """Return status code enum."""
        return self._code

    def to_dict(self) -> dict[str, object]:
        """Serialize result to a dictionary."""
        return {
            "success": self._success,
            "code": self._code.value,
            "message": self._message,
            "data": self._data,
        }


class NodeTelemetry:
    """Thread-safe storage and calculation of per-node micro-benchmarks."""

    def __init__(self, node_id: str) -> None:
        self._node_id: str = node_id
        self._execution_time_ns: int = 0
        self._peak_dbfs: float = DspBaseConstants.SILENCE_DBFS
        self._rms_dbfs: float = DspBaseConstants.SILENCE_DBFS
        self._is_bypassed: bool = False
        self._custom_metrics: dict[str, float | str | bool] = {}

    def update_timing(self, execution_time_ns: int) -> bool:
        """Update last execution time in nanoseconds."""
        self._execution_time_ns = max(0, execution_time_ns)
        return True

    def update_levels(self, peak_dbfs: float, rms_dbfs: float) -> bool:
        """Update signal amplitude levels in dBFS."""
        self._peak_dbfs = peak_dbfs
        self._rms_dbfs = rms_dbfs
        return True

    def set_bypassed(self, bypassed: bool) -> bool:
        """Set whether the node is currently in bypass."""
        self._is_bypassed = bypassed
        return True

    def set_custom_metric(self, key: str, value: float | str | bool) -> bool:
        """Add or update an algorithm-specific custom metric."""
        self._custom_metrics[key] = value
        return True

    def get_execution_time_ns(self) -> int:
        """Return last execution time in nanoseconds."""
        return self._execution_time_ns

    def get_execution_time_us(self) -> float:
        """Return last execution time in microseconds."""
        return self._execution_time_ns / DspBaseConstants.NS_PER_US

    def get_execution_time_ms(self) -> float:
        """Return last execution time in milliseconds."""
        return self._execution_time_ns / DspBaseConstants.NS_PER_MS

    def is_bypassed(self) -> bool:
        """Return True if node was bypassed on the last processing cycle."""
        return self._is_bypassed

    def get_peak_dbfs(self) -> float:
        """Return peak level in dBFS."""
        return self._peak_dbfs

    def get_rms_dbfs(self) -> float:
        """Return RMS level in dBFS."""
        return self._rms_dbfs

    def to_dict(self) -> dict[str, object]:
        """Serialize telemetry metrics to a dictionary."""
        return {
            TelemetryKeys.NODE_ID: self._node_id,
            TelemetryKeys.EXECUTION_TIME_NS: self._execution_time_ns,
            TelemetryKeys.EXECUTION_TIME_US: self.get_execution_time_us(),
            TelemetryKeys.EXECUTION_TIME_MS: self.get_execution_time_ms(),
            TelemetryKeys.PEAK_DBFS: self._peak_dbfs,
            TelemetryKeys.RMS_DBFS: self._rms_dbfs,
            TelemetryKeys.IS_BYPASSED: self._is_bypassed,
            TelemetryKeys.CUSTOM_METRICS: dict(self._custom_metrics),
        }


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
        self._parameters: dict[str, object] = {}
        self._telemetry: NodeTelemetry = NodeTelemetry(node_id=node_id)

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
        self._param_version += 1
        return self._param_version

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

    def sync_from(self, source: "AudioNode") -> bool:
        """Copy configuration, enabled state, and parameters from source without wiping DSP memory."""
        if source.get_sample_rate() != self._sample_rate:
            self.set_sample_rate(source.get_sample_rate())
        self.set_enabled(source.is_enabled())
        self.set_config_mode(source.get_config_mode())
        self.clear_parameters()
        for key, val in source.get_all_parameters().items():
            self.set_parameter(key, val)
        self._implementation_status = source.get_implementation_status()
        self._param_version = source.get_param_version()
        return True

    def get_telemetry(self) -> NodeTelemetry:
        """Return telemetry container."""
        return self._telemetry

    def reset(self) -> bool:
        """Reset internal filter states and histories (base implementation clears telemetry timing)."""
        self._telemetry.update_timing(0)
        return True

    def process(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Template method for audio processing with timing benchmarks and zero-allocation bypass."""
        if not self._enabled:
            self._telemetry.set_bypassed(True)
            self._telemetry.update_timing(0)
            return audio_buffer

        t_start: int = time.perf_counter_ns()
        processed: np.ndarray = self._process_core(audio_buffer)
        t_elapsed: int = time.perf_counter_ns() - t_start

        self._telemetry.set_bypassed(False)
        self._telemetry.update_timing(t_elapsed)
        return processed

    @abstractmethod
    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Subclass core processing logic. Must return processed numpy array."""
        ...


__all__ = [
    "StatusCode",
    "NodeConfigMode",
    "NodeImplementationStatus",
    "DspBaseConstants",
    "TelemetryKeys",
    "ServiceResult",
    "NodeTelemetry",
    "AudioNode",
]
