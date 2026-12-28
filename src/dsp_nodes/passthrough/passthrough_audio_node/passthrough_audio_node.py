"""Unity/trim passthrough placeholder node for filters not yet implemented."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import DspConstants, DspPrimitiveConstants, DspValueValidator, ScratchBuffer
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.dsp_nodes.passthrough.passthrough_constants import PassthroughConstants
from src.dsp_output_controls import CeilingCap, GainStage, GainStageConfig


class PassthroughAudioNode(AudioNode):
    """Unity/trim passthrough node, used today as the ANC placeholder."""

    def __init__(
        self,
        node_id: str,
        name: str,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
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
            self.__m_cap_enabled: bool = False  # on once an output cap was set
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
            gain_res = self.m_set_parameter(IoNodeParamKeys.TRIM, DspConstants.ZERO)
            if gain_res.m_is_err():
                raise ValueError(gain_res.m_get_message())
        except Exception as exc:
            raise RuntimeError(f"Failed initializing PassthroughAudioNode: {exc}") from exc
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Reset cached gain, cap, and polarity fields alongside parameter dictionary."""
        ok = False
        try:
            self.__m_cap_enabled = False
            gain_ok = self.__m_gain.m_restore_defaults()
            cap_ok = self.__m_cap.m_restore_defaults()
            ok = super().m_clear_parameters()
            return ok and gain_ok and cap_ok
        except Exception:
            return False
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free check of m_set_parameter: a batch is checked before any is set."""
        try:
            if param_name in IoNodeParamKeys.INPUT_GAIN_ALIASES:
                parsed = self.__m_gain.m_validate_gain_db(value)
            elif param_name == IoNodeParamKeys.OUTPUT_CAP:
                parsed = self.__m_cap.m_validate_cap_db(value)
            elif param_name == IoNodeParamKeys.PHASE_INVERT:
                parsed = DspValueValidator.s_ParseBool(
                    value, DspPrimitiveConstants.MSG_INVALID_PARAM_BOOL.format(name=param_name)
                )
            else:
                return super().m_validate_parameter(param_name, value)
            if parsed.m_is_err() or parsed.m_get_data() is None:
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=StatusCode.INVALID_PARAMETER, data=False
                )
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.INVALID_PARAMETER, False)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate numeric gain/trim, output cap, and polarity flags cleanly."""
        try:
            if param_name in IoNodeParamKeys.INPUT_GAIN_ALIASES:
                gain_res = self.__m_gain.m_set_gain_db(value)
                numeric = gain_res.m_get_data()
                if gain_res.m_is_err() or numeric is None:
                    return ServiceResult.s_Err(
                        gain_res.m_get_message(),
                        code=StatusCode.INVALID_PARAMETER,
                        data=False,
                    )
                for alias in IoNodeParamKeys.INPUT_GAIN_ALIASES:
                    if alias != param_name:
                        self.m_parameters.pop(alias, None)
                return super().m_set_parameter(param_name, numeric)

            if param_name == IoNodeParamKeys.OUTPUT_CAP:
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

            if param_name == IoNodeParamKeys.PHASE_INVERT:
                parsed = DspValueValidator.s_ParseBool(
                    value, DspPrimitiveConstants.MSG_INVALID_PARAM_BOOL.format(name=param_name)
                )
                flag = parsed.m_get_data()
                if parsed.m_is_err() or flag is None:
                    return ServiceResult.s_Err(
                        parsed.m_get_message(),
                        code=StatusCode.INVALID_PARAMETER,
                        data=False,
                    )
                if not self.__m_gain.m_set_invert(flag):
                    return ServiceResult.s_Err(
                        "Polarity was not applied", code=StatusCode.ERROR, data=False
                    )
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
            block_length = int(audio_buffer.shape[0])
            if block_length <= 0 or (self.__m_gain.m_is_identity() and not self.__m_cap_enabled):
                return audio_buffer
            self.__m_out_buf = ScratchBuffer.s_Ensure(self.__m_out_buf, block_length)
            np.copyto(self.__m_out_buf[:block_length], audio_buffer, casting="unsafe")
            if not self.__m_gain.m_is_identity() and not self.__m_gain.m_process_inplace(
                self.__m_out_buf, block_length
            ):
                raise RuntimeError("GainStage.m_process_inplace reported failure")
            if self.__m_cap_enabled and not self.__m_cap.m_process_inplace(
                self.__m_out_buf, block_length
            ):
                raise RuntimeError("CeilingCap.m_process_inplace reported failure")
            return self.__m_out_buf[:block_length]
        except Exception as exc:
            raise RuntimeError(f"PassthroughAudioNode processing failed: {exc}") from exc
        finally:
            pass
