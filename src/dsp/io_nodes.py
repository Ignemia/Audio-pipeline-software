"""Real-time Mic Input Conditioning and Virtual Output DSP nodes (Milestone 09, Task 9-001)."""

from typing import ClassVar
import numpy as np

from src.dsp.base import (
    AudioNode,
    DspBaseConstants,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp.primitives import (
    DcBlockerFilter,
    DspPrimitiveConstants,
    DspUnitConverter,
    DspValueValidator,
    ParameterSmoother,
)


class IoNodeConstants:
    """Bounds, defaults, and validation error strings for MicInputNode and VirtualOutputNode."""

    MIN_GAIN_DB: float = -24.0
    MAX_GAIN_DB: float = 24.0
    MIN_CAP_DB: float = -36.0
    MAX_CAP_DB: float = 0.0
    DEFAULT_CAP_DB: float = 0.0
    MIN_SMOOTH_MS: float = 0.0
    MAX_SMOOTH_MS: float = 30.0
    DEFAULT_SMOOTH_MS: float = 5.0
    DC_CUTOFF_HZ: float = 5.0
    SAFETY_LIMIT: float = 1.0
    PHASE_NORMAL: float = 1.0
    PHASE_INVERTED: float = -1.0
    INITIAL_SCRATCH_CAPACITY: int = 1024
    ZERO_FLOAT: float = 0.0
    UNITY: float = 1.0
    DEFAULT_INPUT_DEV: str = "Shure MV7"
    DEFAULT_OUTPUT_DEST: str = "VB-Cable In"
    MSG_INVALID_GAIN: str = "Gain/trim must be a finite number in [-24.0, +24.0] dB"
    MSG_INVALID_CAP: str = "Output cap ceiling must be a finite number in [-36.0, 0.0] dBFS"
    MSG_INVALID_SMOOTH: str = "Smoothing duration must be a finite number in [0.0, 30.0] ms"
    MSG_INVALID_BOOL: str = "Boolean parameter expected"


class IoNodeParamKeys:
    """Canonical parameter and alias keys matching mockup JSON state."""

    DEV: str = "dev"
    TRIM: str = "trim"
    GAIN: str = "gain"
    GAIN_LEGACY: str = "gain_db"
    DC_BLOCK: str = "dcBlock"
    PHASE_INVERT: str = "phaseInvert"
    GAIN_SMOOTH_MS: str = "gainSmoothMs"
    DEST: str = "dest"
    OUTPUT_CAP: str = "outputCap"
    INPUT_GAIN_ALIASES: ClassVar[tuple[str, ...]] = (TRIM, GAIN, GAIN_LEGACY)
    OUTPUT_GAIN_ALIASES: ClassVar[tuple[str, ...]] = (GAIN, TRIM, GAIN_LEGACY)


class IoNodeTelemetryKeys:
    """Canonical telemetry custom_metrics keys published by I/O nodes."""

    TRIM_DB: str = "trim_db"
    DC_BLOCK: str = "dc_block"
    PHASE_INVERT: str = "phase_invert"
    GAIN_SMOOTH_MS: str = "gain_smooth_ms"
    DC_OFFSET_EST: str = "dc_offset_est"
    GAIN_DB: str = "gain_db"
    OUTPUT_CAP_DBFS: str = "output_cap_dbfs"
    CLIPPED_SAMPLES: str = "clipped_samples"
    IS_CLIPPING: str = "is_clipping"
    CAP_ENGAGED: str = "cap_engaged"
    HEADROOM_DB: str = "headroom_db"


class IoPresetCatalog:
    """Pre-defined presets matching UI preset chips for Mic Input and Virtual Output."""

    INPUT_PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        "close": {IoNodeParamKeys.TRIM: 0.0, IoNodeParamKeys.DC_BLOCK: True, IoNodeParamKeys.PHASE_INVERT: False},
        "far": {IoNodeParamKeys.TRIM: 5.0, IoNodeParamKeys.DC_BLOCK: True, IoNodeParamKeys.PHASE_INVERT: False},
    }
    OUTPUT_PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        "standard": {IoNodeParamKeys.GAIN: 0.0, IoNodeParamKeys.OUTPUT_CAP: 0.0},
        "boost": {IoNodeParamKeys.GAIN: 2.0, IoNodeParamKeys.OUTPUT_CAP: -0.5},
    }


class MicInputNode(AudioNode):
    """Pre-chain vocal conditioning: 5 Hz DC blocker, smoothed +-24 dB trim, and 180 deg invert."""

    def __init__(
        self,
        node_id: str = "input",
        name: str = "Mic Input",
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        super().__init__(
            node_id=node_id,
            name=name,
            sample_rate=sample_rate,
            implementation_status=implementation_status,
        )
        self._trim_db: float = IoNodeConstants.ZERO_FLOAT
        self._dc_block: bool = True
        self._phase_invert: bool = False
        self._smooth_ms: float = IoNodeConstants.DEFAULT_SMOOTH_MS
        self._has_processed_block: bool = False
        self._dc_filter: DcBlockerFilter = DcBlockerFilter(
            sample_rate=sample_rate,
            cutoff_hz=IoNodeConstants.DC_CUTOFF_HZ,
        )
        self._gain_smoother: ParameterSmoother = ParameterSmoother(
            initial_value=IoNodeConstants.UNITY,
            sample_rate=sample_rate,
            smooth_ms=self._smooth_ms,
        )
        cap = IoNodeConstants.INITIAL_SCRATCH_CAPACITY
        self._scratch: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._gain_ramp: np.ndarray = np.ones(cap, dtype=np.float32)
        self._out_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._init_default_parameters()

    def _init_default_parameters(self) -> bool:
        """Populate canonical default dictionary values."""
        self._trim_db = IoNodeConstants.ZERO_FLOAT
        self._dc_block = True
        self._phase_invert = False
        self._smooth_ms = IoNodeConstants.DEFAULT_SMOOTH_MS
        self._dc_filter.configure(sample_rate=self._sample_rate, cutoff_hz=IoNodeConstants.DC_CUTOFF_HZ)
        self._gain_smoother.configure(sample_rate=self._sample_rate, smooth_ms=self._smooth_ms)
        self._gain_smoother.reset(IoNodeConstants.UNITY)
        self._parameters[IoNodeParamKeys.DEV] = IoNodeConstants.DEFAULT_INPUT_DEV
        self._parameters[IoNodeParamKeys.TRIM] = self._trim_db
        self._parameters[IoNodeParamKeys.DC_BLOCK] = self._dc_block
        self._parameters[IoNodeParamKeys.PHASE_INVERT] = self._phase_invert
        self._parameters[IoNodeParamKeys.GAIN_SMOOTH_MS] = self._smooth_ms
        return True

    def _effective_linear_target(self) -> float:
        """Compute signed linear target gain combining trim_db and polarity inversion."""
        sign = IoNodeConstants.PHASE_INVERTED if self._phase_invert else IoNodeConstants.PHASE_NORMAL
        return sign * DspUnitConverter.db_to_linear(self._trim_db)

    def _ensure_scratch_capacity(self, block_len: int) -> bool:
        """Grow pre-allocated scratch buffers only when block size exceeds capacity."""
        if self._out_buf.shape[0] < block_len:
            self._scratch = np.zeros(block_len, dtype=np.float32)
            self._gain_ramp = np.ones(block_len, dtype=np.float32)
            self._out_buf = np.zeros(block_len, dtype=np.float32)
        return True

    def set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure DC blocker and smoother coefficients on sample rate change."""
        res = super().set_sample_rate(sample_rate)
        if res.is_ok():
            self._dc_filter.configure(
                sample_rate=self._sample_rate,
                cutoff_hz=IoNodeConstants.DC_CUTOFF_HZ,
            )
            self._gain_smoother.configure(
                sample_rate=self._sample_rate,
                smooth_ms=self._smooth_ms,
            )
            self._gain_smoother.reset(self._effective_linear_target())
        return res

    def clear_parameters(self) -> bool:
        """Reset cached conditioning fields and parameter map back to defaults before hydration."""
        res = super().clear_parameters()
        self._trim_db = IoNodeConstants.ZERO_FLOAT
        self._dc_block = True
        self._phase_invert = False
        self._smooth_ms = IoNodeConstants.DEFAULT_SMOOTH_MS
        self._has_processed_block = False
        self._gain_smoother.configure(sample_rate=self._sample_rate, smooth_ms=self._smooth_ms)
        self._gain_smoother.reset(IoNodeConstants.UNITY)
        self._dc_filter.reset()
        return res

    def set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply trim, dcBlock, phaseInvert, gainSmoothMs, or device label."""
        if param_name in IoNodeParamKeys.INPUT_GAIN_ALIASES:
            parsed = DspValueValidator.parse_finite_float(
                value,
                IoNodeConstants.MIN_GAIN_DB,
                IoNodeConstants.MAX_GAIN_DB,
                IoNodeConstants.MSG_INVALID_GAIN,
            )
            numeric = parsed.get_data()
            if parsed.is_err() or numeric is None:
                return ServiceResult.err(parsed.get_message(), code=parsed.get_code(), data=False)
            for alias in IoNodeParamKeys.INPUT_GAIN_ALIASES:
                if alias != IoNodeParamKeys.TRIM:
                    self._parameters.pop(alias, None)
            self._trim_db = numeric
            self._gain_smoother.set_target(
                self._effective_linear_target(),
                immediate=not self._has_processed_block,
            )
            return super().set_parameter(IoNodeParamKeys.TRIM, numeric)

        if param_name == IoNodeParamKeys.DC_BLOCK:
            parsed_b = DspValueValidator.parse_bool(value, IoNodeConstants.MSG_INVALID_BOOL)
            flag = parsed_b.get_data()
            if parsed_b.is_err() or flag is None:
                return ServiceResult.err(parsed_b.get_message(), code=parsed_b.get_code(), data=False)
            self._dc_block = flag
            return super().set_parameter(param_name, flag)

        if param_name == IoNodeParamKeys.PHASE_INVERT:
            parsed_p = DspValueValidator.parse_bool(value, IoNodeConstants.MSG_INVALID_BOOL)
            inv = parsed_p.get_data()
            if parsed_p.is_err() or inv is None:
                return ServiceResult.err(parsed_p.get_message(), code=parsed_p.get_code(), data=False)
            self._phase_invert = inv
            self._gain_smoother.set_target(
                self._effective_linear_target(),
                immediate=not self._has_processed_block,
            )
            return super().set_parameter(param_name, inv)

        if param_name == IoNodeParamKeys.GAIN_SMOOTH_MS:
            parsed_s = DspValueValidator.parse_finite_float(
                value,
                IoNodeConstants.MIN_SMOOTH_MS,
                IoNodeConstants.MAX_SMOOTH_MS,
                IoNodeConstants.MSG_INVALID_SMOOTH,
            )
            ms_val = parsed_s.get_data()
            if parsed_s.is_err() or ms_val is None:
                return ServiceResult.err(parsed_s.get_message(), code=parsed_s.get_code(), data=False)
            self._smooth_ms = ms_val
            self._gain_smoother.configure(sample_rate=self._sample_rate, smooth_ms=ms_val)
            return super().set_parameter(param_name, ms_val)

        return super().set_parameter(param_name, value)

    def reset(self) -> bool:
        """Reset DC blocker state and snap gain smoother cleanly to target."""
        self._dc_filter.reset()
        self._gain_smoother.reset(self._effective_linear_target())
        self._has_processed_block = False
        return True

    def create_audition_clone(self) -> AudioNode:
        """Create an isolated stateful clone for AuditionShadowPool."""
        clone = MicInputNode(
            node_id=self._node_id,
            name=self._name,
            sample_rate=self._sample_rate,
            implementation_status=self._implementation_status,
        )
        clone.sync_from(self)
        return clone

    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Scrub NaN/Inf, apply 5 Hz DC blocker, multiply by smoothed signed gain ramp."""
        n = int(audio_buffer.shape[0])
        if n <= 0:
            return audio_buffer
        self._ensure_scratch_capacity(n)
        DspUnitConverter.sanitize_into(audio_buffer, self._scratch)
        if self._dc_block:
            self._dc_filter.process_into(self._scratch[:n], self._out_buf)
        else:
            np.copyto(self._out_buf[:n], self._scratch[:n], casting="unsafe")

        self._gain_smoother.fill_ramp(self._gain_ramp, n)
        np.multiply(self._out_buf[:n], self._gain_ramp[:n], out=self._out_buf[:n])
        self._has_processed_block = True

        self._telemetry.set_custom_metric(IoNodeTelemetryKeys.TRIM_DB, self._trim_db)
        self._telemetry.set_custom_metric(IoNodeTelemetryKeys.DC_BLOCK, self._dc_block)
        self._telemetry.set_custom_metric(IoNodeTelemetryKeys.PHASE_INVERT, self._phase_invert)
        self._telemetry.set_custom_metric(IoNodeTelemetryKeys.GAIN_SMOOTH_MS, self._smooth_ms)
        self._telemetry.set_custom_metric(
            IoNodeTelemetryKeys.DC_OFFSET_EST,
            round(self._dc_filter.get_dc_estimate(), 6) if self._dc_block else IoNodeConstants.ZERO_FLOAT,
        )
        return self._out_buf[:n]


class VirtualOutputNode(AudioNode):
    """Post-chain master gain (+-24 dB) with smoothed outputCap [-36..0 dBFS] & hard [-1, +1] guard."""

    def __init__(
        self,
        node_id: str = "output",
        name: str = "Virtual Output",
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        super().__init__(
            node_id=node_id,
            name=name,
            sample_rate=sample_rate,
            implementation_status=implementation_status,
        )
        self._gain_db: float = IoNodeConstants.ZERO_FLOAT
        self._cap_db: float = IoNodeConstants.DEFAULT_CAP_DB
        self._smooth_ms: float = IoNodeConstants.DEFAULT_SMOOTH_MS
        self._clipped_samples: int = 0
        self._has_processed_block: bool = False
        self._gain_smoother: ParameterSmoother = ParameterSmoother(
            initial_value=IoNodeConstants.UNITY,
            sample_rate=sample_rate,
            smooth_ms=self._smooth_ms,
        )
        self._cap_smoother: ParameterSmoother = ParameterSmoother(
            initial_value=IoNodeConstants.SAFETY_LIMIT,
            sample_rate=sample_rate,
            smooth_ms=self._smooth_ms,
        )
        cap = IoNodeConstants.INITIAL_SCRATCH_CAPACITY
        self._gain_ramp: np.ndarray = np.ones(cap, dtype=np.float32)
        self._cap_ramp: np.ndarray = np.ones(cap, dtype=np.float32)
        self._abs_scratch: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._out_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._init_default_parameters()

    def _init_default_parameters(self) -> bool:
        """Initialize canonical master output parameters."""
        self._gain_db = IoNodeConstants.ZERO_FLOAT
        self._cap_db = IoNodeConstants.DEFAULT_CAP_DB
        self._smooth_ms = IoNodeConstants.DEFAULT_SMOOTH_MS
        self._gain_smoother.configure(sample_rate=self._sample_rate, smooth_ms=self._smooth_ms)
        self._cap_smoother.configure(sample_rate=self._sample_rate, smooth_ms=self._smooth_ms)
        self._gain_smoother.reset(IoNodeConstants.UNITY)
        self._cap_smoother.reset(IoNodeConstants.SAFETY_LIMIT)
        self._parameters[IoNodeParamKeys.DEST] = IoNodeConstants.DEFAULT_OUTPUT_DEST
        self._parameters[IoNodeParamKeys.GAIN] = self._gain_db
        self._parameters[IoNodeParamKeys.OUTPUT_CAP] = self._cap_db
        self._parameters[IoNodeParamKeys.GAIN_SMOOTH_MS] = self._smooth_ms
        return True

    def _ensure_scratch_capacity(self, block_len: int) -> bool:
        """Grow pre-allocated buffers only when block length increases."""
        if self._out_buf.shape[0] < block_len:
            self._gain_ramp = np.ones(block_len, dtype=np.float32)
            self._cap_ramp = np.ones(block_len, dtype=np.float32)
            self._abs_scratch = np.zeros(block_len, dtype=np.float32)
            self._out_buf = np.zeros(block_len, dtype=np.float32)
        return True

    def get_clipped_samples(self) -> int:
        """Return cumulative sample count clipped at +-1.0 hardware boundary."""
        return self._clipped_samples

    def set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure gain and ceiling smoothers on sample rate change."""
        res = super().set_sample_rate(sample_rate)
        if res.is_ok():
            self._gain_smoother.configure(sample_rate=self._sample_rate, smooth_ms=self._smooth_ms)
            self._cap_smoother.configure(sample_rate=self._sample_rate, smooth_ms=self._smooth_ms)
            self._gain_smoother.reset(DspUnitConverter.db_to_linear(self._gain_db))
            self._cap_smoother.reset(
                min(IoNodeConstants.SAFETY_LIMIT, DspUnitConverter.db_to_linear(self._cap_db))
            )
        return res

    def clear_parameters(self) -> bool:
        """Restore factory defaults cleanly prior to hydration or rollback."""
        res = super().clear_parameters()
        self._gain_db = IoNodeConstants.ZERO_FLOAT
        self._cap_db = IoNodeConstants.DEFAULT_CAP_DB
        self._smooth_ms = IoNodeConstants.DEFAULT_SMOOTH_MS
        self._clipped_samples = 0
        self._has_processed_block = False
        self._gain_smoother.configure(sample_rate=self._sample_rate, smooth_ms=self._smooth_ms)
        self._cap_smoother.configure(sample_rate=self._sample_rate, smooth_ms=self._smooth_ms)
        self._gain_smoother.reset(IoNodeConstants.UNITY)
        self._cap_smoother.reset(IoNodeConstants.SAFETY_LIMIT)
        return res

    def set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply master gain, outputCap ceiling, gainSmoothMs, or dest."""
        if param_name in IoNodeParamKeys.OUTPUT_GAIN_ALIASES:
            parsed = DspValueValidator.parse_finite_float(
                value,
                IoNodeConstants.MIN_GAIN_DB,
                IoNodeConstants.MAX_GAIN_DB,
                IoNodeConstants.MSG_INVALID_GAIN,
            )
            numeric = parsed.get_data()
            if parsed.is_err() or numeric is None:
                return ServiceResult.err(parsed.get_message(), code=parsed.get_code(), data=False)
            for alias in IoNodeParamKeys.OUTPUT_GAIN_ALIASES:
                if alias != IoNodeParamKeys.GAIN:
                    self._parameters.pop(alias, None)
            self._gain_db = numeric
            self._gain_smoother.set_target(
                DspUnitConverter.db_to_linear(numeric),
                immediate=not self._has_processed_block,
            )
            return super().set_parameter(IoNodeParamKeys.GAIN, numeric)

        if param_name == IoNodeParamKeys.OUTPUT_CAP:
            parsed_c = DspValueValidator.parse_finite_float(
                value,
                IoNodeConstants.MIN_CAP_DB,
                IoNodeConstants.MAX_CAP_DB,
                IoNodeConstants.MSG_INVALID_CAP,
            )
            cap_db = parsed_c.get_data()
            if parsed_c.is_err() or cap_db is None:
                return ServiceResult.err(parsed_c.get_message(), code=parsed_c.get_code(), data=False)
            self._cap_db = cap_db
            self._cap_smoother.set_target(
                min(IoNodeConstants.SAFETY_LIMIT, DspUnitConverter.db_to_linear(cap_db)),
                immediate=not self._has_processed_block,
            )
            return super().set_parameter(param_name, cap_db)

        if param_name == IoNodeParamKeys.GAIN_SMOOTH_MS:
            parsed_s = DspValueValidator.parse_finite_float(
                value,
                IoNodeConstants.MIN_SMOOTH_MS,
                IoNodeConstants.MAX_SMOOTH_MS,
                IoNodeConstants.MSG_INVALID_SMOOTH,
            )
            ms_val = parsed_s.get_data()
            if parsed_s.is_err() or ms_val is None:
                return ServiceResult.err(parsed_s.get_message(), code=parsed_s.get_code(), data=False)
            self._smooth_ms = ms_val
            self._gain_smoother.configure(sample_rate=self._sample_rate, smooth_ms=ms_val)
            self._cap_smoother.configure(sample_rate=self._sample_rate, smooth_ms=ms_val)
            return super().set_parameter(param_name, ms_val)

        return super().set_parameter(param_name, value)

    def reset(self) -> bool:
        """Reset clip counter and snap smoothers cleanly."""
        self._clipped_samples = 0
        self._has_processed_block = False
        self._gain_smoother.reset(DspUnitConverter.db_to_linear(self._gain_db))
        self._cap_smoother.reset(
            min(IoNodeConstants.SAFETY_LIMIT, DspUnitConverter.db_to_linear(self._cap_db))
        )
        return True

    def create_audition_clone(self) -> AudioNode:
        """Create an independent clone for AuditionShadowPool."""
        clone = VirtualOutputNode(
            node_id=self._node_id,
            name=self._name,
            sample_rate=self._sample_rate,
            implementation_status=self._implementation_status,
        )
        clone.sync_from(self)
        return clone

    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Apply smoothed master gain, enforce outputCap & +-1.0 guard, emit telemetry."""
        n = int(audio_buffer.shape[0])
        if n <= 0:
            return audio_buffer
        self._ensure_scratch_capacity(n)
        DspUnitConverter.sanitize_into(audio_buffer, self._out_buf)
        self._gain_smoother.fill_ramp(self._gain_ramp, n)
        np.multiply(self._out_buf[:n], self._gain_ramp[:n], out=self._out_buf[:n])

        self._cap_smoother.fill_ramp(self._cap_ramp, n)
        np.minimum(
            self._cap_ramp[:n],
            np.float32(IoNodeConstants.SAFETY_LIMIT),
            out=self._cap_ramp[:n],
        )
        np.abs(self._out_buf[:n], out=self._abs_scratch[:n])
        clip_hits = int(np.count_nonzero(self._abs_scratch[:n] > IoNodeConstants.SAFETY_LIMIT))
        cap_hits = int(np.count_nonzero(self._abs_scratch[:n] > self._cap_ramp[:n]))
        self._clipped_samples += clip_hits

        np.clip(
            self._out_buf[:n],
            -self._cap_ramp[:n],
            self._cap_ramp[:n],
            out=self._out_buf[:n],
        )
        self._has_processed_block = True

        post_peak = float(np.max(np.abs(self._out_buf[:n])))
        headroom_db = -DspUnitConverter.linear_to_db(max(post_peak, DspPrimitiveConstants.EPSILON))
        self._telemetry.set_custom_metric(IoNodeTelemetryKeys.GAIN_DB, self._gain_db)
        self._telemetry.set_custom_metric(IoNodeTelemetryKeys.OUTPUT_CAP_DBFS, self._cap_db)
        self._telemetry.set_custom_metric(IoNodeTelemetryKeys.GAIN_SMOOTH_MS, self._smooth_ms)
        self._telemetry.set_custom_metric(
            IoNodeTelemetryKeys.CLIPPED_SAMPLES,
            float(self._clipped_samples),
        )
        self._telemetry.set_custom_metric(IoNodeTelemetryKeys.IS_CLIPPING, clip_hits > 0)
        self._telemetry.set_custom_metric(IoNodeTelemetryKeys.CAP_ENGAGED, cap_hits > 0)
        self._telemetry.set_custom_metric(IoNodeTelemetryKeys.HEADROOM_DB, round(headroom_db, 2))
        return self._out_buf[:n]


__all__ = [
    "IoNodeConstants",
    "IoNodeParamKeys",
    "IoNodeTelemetryKeys",
    "IoPresetCatalog",
    "MicInputNode",
    "VirtualOutputNode",
]
