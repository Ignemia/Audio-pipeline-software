"""Common base of the nodes at both ends of the chain: a smoothed gain that fails safe."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    AudioNodeConstants,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import BypassCrossfader, DspUnitConverter
from src.dsp_nodes.io_common.io_node_constants import IoNodeConstants
from src.dsp_nodes.io_common.io_node_param_keys import IoNodeParamKeys
from src.dsp_output_controls import (
    FaultFallbackStage,
    GainStage,
    GainStageConfig,
    LevelStageConstants,
)


class IoLevelNode(AudioNode):
    """Owns the gain, its smoothing time and the output array of an I/O node.

    A subclass adds its own stages and settings through m_configure_parts,
    m_restore_default_parameters, m_apply_smooth_ms and m_get_fallback_limit.
    """

    def __init__(
        self,
        node_id: str,
        name: str,
        sample_rate: int,
        implementation_status: NodeImplementationStatus,
        gain_keys: tuple[str, ...],
    ) -> None:
        """Accept the gain under every name in gain_keys and show it under the first."""
        try:
            super().__init__(
                node_id=node_id,
                name=name,
                sample_rate=sample_rate,
                implementation_status=implementation_status,
            )
            self.m_install_bypass_transition(BypassCrossfader(sample_rate))
            self.__m_gain_keys: tuple[str, ...] = gain_keys
            self.__m_fallback: FaultFallbackStage = FaultFallbackStage()
            self.m_gain: GainStage = GainStage(
                sample_rate,
                GainStageConfig(
                    IoNodeConstants.MIN_GAIN_DB,
                    IoNodeConstants.MAX_GAIN_DB,
                    IoNodeConstants.DEFAULT_SMOOTH_MS,
                    IoNodeConstants.MAX_SMOOTH_MS,
                    IoNodeConstants.MSG_INVALID_GAIN,
                    IoNodeConstants.MSG_INVALID_SMOOTH,
                ),
            )
            self.m_out_buf: np.ndarray = np.zeros(
                IoNodeConstants.INITIAL_SCRATCH_CAPACITY, dtype=np.float32
            )
        except Exception as exc:
            raise RuntimeError(f"Failed initializing IoLevelNode: {exc}") from exc
        finally:
            pass

    def m_configure_parts(self) -> bool:
        """Hook: give the present sample rate to the stages of the subclass."""
        try:
            return True
        except Exception:
            return False
        finally:
            pass

    def m_restore_default_parameters(self) -> bool:
        """Set the gain defaults and show them; a subclass adds its own."""
        try:
            if not self.m_gain.m_restore_defaults():
                return False
            self.m_parameters[self.__m_gain_keys[0]] = self.m_gain.m_get_gain_db()
            self.m_parameters[IoNodeParamKeys.GAIN_SMOOTH_MS] = self.m_gain.m_get_smooth_ms()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_apply_smooth_ms(self, value: object) -> ServiceResult[float]:
        """Set the smoothing time of every stage that glides; return the parsed time."""
        try:
            return self.m_gain.m_set_smooth_ms(value)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_get_fallback_limit(self) -> float:
        """Return the linear peak that the output of a faulted block never exceeds."""
        try:
            return LevelStageConstants.SAFETY_LIMIT
        except Exception as exc:
            raise RuntimeError(f"No fallback limit: {exc}") from exc
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure the gain and the stages of the subclass on a sample rate change."""
        try:
            res = super().m_set_sample_rate(sample_rate)
            if res.m_is_err():
                return res
            results = [self.m_configure_parts(), self.m_gain.m_configure(self.m_sample_rate)]
            if not all(results):
                return ServiceResult.s_Err(
                    AudioNodeConstants.MSG_SAMPLE_RATE_NOT_TAKEN, code=StatusCode.ERROR, data=False
                )
            return res
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Sample rate update failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Return to the factory defaults before saved settings are applied."""
        try:
            cleared = super().m_clear_parameters()
            restored = self.m_restore_default_parameters()
            return cleared and restored
        except Exception:
            return False
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Check a gain or smoothing time without setting it; accept other names."""
        try:
            if param_name in self.__m_gain_keys:
                parsed = self.m_gain.m_validate_gain_db(value)
            elif param_name == IoNodeParamKeys.GAIN_SMOOTH_MS:
                parsed = self.m_gain.m_validate_smooth_ms(value)
            else:
                return super().m_validate_parameter(param_name, value)
            if parsed.m_is_err() or parsed.m_get_data() is None:
                return ServiceResult.s_Err(parsed.m_get_message(), parsed.m_get_code(), False)
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.INVALID_PARAMETER, False)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Set the gain or the smoothing time; other names are only stored."""
        try:
            if param_name in self.__m_gain_keys:
                applied = self.m_gain.m_set_gain_db(value)
                shown_name = self.__m_gain_keys[0]
            elif param_name == IoNodeParamKeys.GAIN_SMOOTH_MS:
                applied = self.m_apply_smooth_ms(value)
                shown_name = param_name
            else:
                return super().m_set_parameter(param_name, value)
            number = applied.m_get_data()
            if applied.m_is_err() or number is None:
                return ServiceResult.s_Err(applied.m_get_message(), applied.m_get_code(), False)
            if param_name in self.__m_gain_keys:
                for other_name in self.__m_gain_keys[1:]:
                    self.m_parameters.pop(other_name, None)
            return super().m_set_parameter(shown_name, number)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed setting {self.m_name} parameter: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset the node state and jump to the set gain."""
        try:
            base_ok = super().m_reset()
            return self.m_gain.m_reset() and base_ok
        except Exception:
            return False
        finally:
            pass

    def m_fault_fallback(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Fail safe on fault: sanitized, never louder than the gain setting, limited."""
        try:
            gain = DspUnitConverter.s_DbToLinear(self.m_gain.m_get_gain_db())
            return self.__m_fallback.m_apply(audio_buffer, gain, self.m_get_fallback_limit())
        except Exception:
            return np.zeros_like(audio_buffer)
        finally:
            pass
