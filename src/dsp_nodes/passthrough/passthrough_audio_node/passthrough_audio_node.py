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
from src.dsp_nodes.passthrough.passthrough_constants import PassthroughConstants
from src.dsp_output_controls import CeilingCap, GainStage, GainStageConfig, LevelStageConstants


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
        """Initialize passthrough placeholder node with optional gain and output cap."""
        try:
            super().__init__(
                node_id=node_id,
                name=name,
                sample_rate=sample_rate,
                implementation_status=implementation_status,
            )
            self.__m_cap_enabled: bool = node_id == NodeIds.OUTPUT
            self.__m_gain: GainStage = GainStage(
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
            self.__m_cap: CeilingCap = CeilingCap(
                sample_rate,
                PassthroughConstants.DEFAULT_SMOOTH_MS,
                PassthroughConstants.MSG_INVALID_OUTPUT_CAP,
            )
            self.__m_out_buf: np.ndarray = np.zeros(
                PassthroughConstants.INITIAL_SCRATCH_CAPACITY, dtype=np.float32
            )
            gain_key = (
                PassthroughConstants.PARAM_GAIN_ALT
                if node_id == NodeIds.OUTPUT
                else PassthroughConstants.PARAM_GAIN_DB
            )
            gain_res = self.m_set_parameter(gain_key, default_gain_db)
            if gain_res.m_is_err():
                raise ValueError(gain_res.m_get_message())
            if self.__m_cap_enabled:
                cap_res = self.m_set_parameter(
                    PassthroughConstants.PARAM_OUTPUT_CAP_DB,
                    LevelStageConstants.DEFAULT_CAP_DB,
                )
                if cap_res.m_is_err():
                    raise ValueError(cap_res.m_get_message())
        except Exception as exc:
            raise RuntimeError(f"Failed initializing PassthroughAudioNode: {exc}") from exc
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Reset cached gain, cap, and polarity fields alongside parameter dictionary."""
        ok = False
        try:
            self.__m_cap_enabled = self.m_node_id == NodeIds.OUTPUT
            self.__m_gain.m_restore_defaults()
            self.__m_cap.m_restore_defaults()
            ok = super().m_clear_parameters()
            return ok
        except Exception:
            return False
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate numeric gain/trim, output cap, and polarity flags cleanly."""
        try:
            gain_keys = (
                PassthroughConstants.PARAM_GAIN_DB,
                PassthroughConstants.PARAM_GAIN_ALT,
                PassthroughConstants.PARAM_GAIN_LEGACY,
            )
            if param_name in gain_keys:
                gain_res = self.__m_gain.m_set_gain_db(value)
                numeric = gain_res.m_get_data()
                if gain_res.m_is_err() or numeric is None:
                    return ServiceResult.s_Err(
                        gain_res.m_get_message(),
                        code=StatusCode.INVALID_PARAMETER,
                        data=False,
                    )
                for alias in gain_keys:
                    if alias != param_name:
                        self.m_parameters.pop(alias, None)
                return super().m_set_parameter(param_name, numeric)

            if param_name == PassthroughConstants.PARAM_OUTPUT_CAP_DB:
                cap_res = self.__m_cap.m_set_cap_db(value)
                cap_db = cap_res.m_get_data()
                if cap_res.m_is_err() or cap_db is None:
                    return ServiceResult.s_Err(
                        cap_res.m_get_message(),
                        code=StatusCode.INVALID_PARAMETER,
                        data=False,
                    )
                self.__m_cap_enabled = True
                return super().m_set_parameter(param_name, cap_db)

            if param_name == PassthroughConstants.PARAM_PHASE_INVERT:
                parsed = DspValueValidator.s_ParseBool(
                    value, PassthroughConstants.MSG_INVALID_BOOL
                )
                flag = parsed.m_get_data()
                if parsed.m_is_err() or flag is None:
                    return ServiceResult.s_Err(
                        parsed.m_get_message(),
                        code=StatusCode.INVALID_PARAMETER,
                        data=False,
                    )
                self.__m_gain.m_set_invert(flag)
                return super().m_set_parameter(param_name, flag)

            return super().m_set_parameter(param_name, value)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed setting passthrough parameter: {exc}",
                code=StatusCode.ERROR,
                data=False,
            )
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Create a lightweight independent clone preserving gain/cap/phase/enabled/mode."""
        try:
            return self.m_clone_by_construction()
        except Exception as exc:
            raise RuntimeError(f"Failed cloning PassthroughAudioNode: {exc}") from exc
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Apply scalar trim/gain, polarity inversion, and optional hard output cap."""
        try:
            n = int(audio_buffer.shape[0])
            if n <= 0 or (self.__m_gain.m_is_identity() and not self.__m_cap_enabled):
                return audio_buffer
            self.__m_out_buf = ScratchBuffer.s_Ensure(self.__m_out_buf, n)
            np.copyto(self.__m_out_buf[:n], audio_buffer, casting="unsafe")
            if not self.__m_gain.m_is_identity() and not self.__m_gain.m_process_inplace(
                self.__m_out_buf, n
            ):
                raise RuntimeError("GainStage.m_process_inplace reported failure")
            if self.__m_cap_enabled and not self.__m_cap.m_process_inplace(self.__m_out_buf, n):
                raise RuntimeError("CeilingCap.m_process_inplace reported failure")
            return self.__m_out_buf[:n]
        except Exception as exc:
            raise RuntimeError(f"PassthroughAudioNode processing failed: {exc}") from exc
        finally:
            pass
