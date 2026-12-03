"""Unity/trim passthrough placeholder node for filters not yet implemented."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import DspConstants, DspValueValidator, ScratchBuffer
from src.dsp_output_controls import CeilingCap, GainStage, GainStageConfig, LevelStageConstants


class PassthroughConstants:
    """Gain, output-cap, and polarity parameter names, bounds, and messages."""

    PARAM_GAIN_DB: str = "trim"
    PARAM_GAIN_ALT: str = "gain"
    PARAM_GAIN_LEGACY: str = "gain_db"
    PARAM_OUTPUT_CAP_DB: str = "outputCap"
    PARAM_PHASE_INVERT: str = "phaseInvert"
    MIN_GAIN_DB: float = -48.0
    MAX_GAIN_DB: float = 48.0
    MSG_INVALID_GAIN: str = "Gain/trim parameter must be a finite number in [-48.0, 48.0] dB"
    MSG_INVALID_OUTPUT_CAP: str = "Output volume cap must be a finite number in [-36.0, 0.0] dBFS"
    DEFAULT_SMOOTH_MS: float = 0.0
    INITIAL_SCRATCH_CAPACITY: int = 1024
    MSG_INVALID_SMOOTH: str = "Smoothing is fixed at 0 ms for passthrough nodes"
    MSG_INVALID_BOOL: str = "Boolean flag expected"


class PassthroughAudioNode(AudioNode):
    """Unity/trim passthrough DSP placeholder node used during Phase 2 before Phase 3/4 kernels."""

    def __init__(
        self,
        node_id: str,
        name: str,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        default_gain_db: float = DspConstants.ZERO,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.PASSTHROUGH_STUB,
    ) -> None:
        super().__init__(
            node_id=node_id,
            name=name,
            sample_rate=sample_rate,
            implementation_status=implementation_status,
        )
        self._cap_enabled: bool = node_id == NodeIds.OUTPUT
        self._gain: GainStage = GainStage(
            sample_rate,
            GainStageConfig(
                PassthroughConstants.MIN_GAIN_DB,
                PassthroughConstants.MAX_GAIN_DB,
                PassthroughConstants.DEFAULT_SMOOTH_MS,
                PassthroughConstants.DEFAULT_SMOOTH_MS,
                PassthroughConstants.MSG_INVALID_GAIN,
                PassthroughConstants.MSG_INVALID_SMOOTH,
            ),
        )
        self._cap: CeilingCap = CeilingCap(
            sample_rate,
            PassthroughConstants.DEFAULT_SMOOTH_MS,
            PassthroughConstants.MSG_INVALID_OUTPUT_CAP,
        )
        self._out_buf: np.ndarray = np.zeros(
            PassthroughConstants.INITIAL_SCRATCH_CAPACITY, dtype=np.float32
        )
        gain_key = (
            PassthroughConstants.PARAM_GAIN_ALT
            if node_id == NodeIds.OUTPUT
            else PassthroughConstants.PARAM_GAIN_DB
        )
        self.set_parameter(gain_key, default_gain_db)
        if self._cap_enabled:
            self.set_parameter(
                PassthroughConstants.PARAM_OUTPUT_CAP_DB,
                LevelStageConstants.DEFAULT_CAP_DB,
            )

    def clear_parameters(self) -> bool:
        """Reset cached gain, cap, and polarity fields alongside parameter dictionary."""
        self._cap_enabled = self._node_id == NodeIds.OUTPUT
        self._gain.restore_defaults()
        self._cap.restore_defaults()
        return super().clear_parameters()

    def set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate numeric gain/trim, output cap, and polarity flags cleanly."""
        gain_keys = (
            PassthroughConstants.PARAM_GAIN_DB,
            PassthroughConstants.PARAM_GAIN_ALT,
            PassthroughConstants.PARAM_GAIN_LEGACY,
        )
        if param_name in gain_keys:
            gain_res = self._gain.set_gain_db(value)
            numeric = gain_res.get_data()
            if gain_res.is_err() or numeric is None:
                return ServiceResult.err(
                    gain_res.get_message(), code=StatusCode.INVALID_PARAMETER, data=False
                )
            # Keep only the active gain key so competing aliases cannot overwrite on sync_from
            for alias in gain_keys:
                if alias != param_name:
                    self._parameters.pop(alias, None)
            return super().set_parameter(param_name, numeric)

        if param_name == PassthroughConstants.PARAM_OUTPUT_CAP_DB:
            cap_res = self._cap.set_cap_db(value)
            cap_db = cap_res.get_data()
            if cap_res.is_err() or cap_db is None:
                return ServiceResult.err(
                    cap_res.get_message(), code=StatusCode.INVALID_PARAMETER, data=False
                )
            self._cap_enabled = True
            return super().set_parameter(param_name, cap_db)

        if param_name == PassthroughConstants.PARAM_PHASE_INVERT:
            parsed = DspValueValidator.parse_bool(value, PassthroughConstants.MSG_INVALID_BOOL)
            flag = parsed.get_data()
            if parsed.is_err() or flag is None:
                return ServiceResult.err(
                    parsed.get_message(), code=StatusCode.INVALID_PARAMETER, data=False
                )
            self._gain.set_invert(flag)
            return super().set_parameter(param_name, flag)

        return super().set_parameter(param_name, value)

    def create_audition_clone(self) -> AudioNode:
        """Create a lightweight independent clone preserving gain/cap/phase/enabled/mode."""
        return self._clone_by_construction()

    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Apply scalar trim/gain, polarity inversion, and optional hard output cap."""
        n = int(audio_buffer.shape[0])
        if n <= 0 or (self._gain.is_identity() and not self._cap_enabled):
            return audio_buffer
        self._out_buf = ScratchBuffer.ensure(self._out_buf, n)
        np.copyto(self._out_buf[:n], audio_buffer, casting="unsafe")
        if not self._gain.is_identity():
            self._gain.process_inplace(self._out_buf, n)
        if self._cap_enabled:
            self._cap.process_inplace(self._out_buf, n)
        return self._out_buf[:n]
