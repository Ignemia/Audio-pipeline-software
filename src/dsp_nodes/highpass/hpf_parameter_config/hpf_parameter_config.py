"""Validated high-pass parameter store and effective-Q resolver."""

from src.dsp_core import NodeConfigMode, ServiceResult, StatusCode
from src.dsp_math import DspValueValidator, HighPassSosDesigner
from src.dsp_nodes.highpass.enums import HpfSlopeOrder
from src.dsp_nodes.highpass.hpf_constants import HpfConstants
from src.dsp_nodes.highpass.hpf_param_keys import HpfParamKeys


class HpfParameterConfig:
    """Parses, stores and resolves cutoff / slope / qFactor for HighPassFilterNode."""

    __m_cutoff_hz: float
    __m_slope: HpfSlopeOrder
    __m_q_factor: float

    def __init__(self) -> None:
        """Start at the calibrated defaults."""
        try:
            if not self.m_reset_defaults():
                raise RuntimeError("Failed restoring HpfParameterConfig defaults")
        except Exception as exc:
            raise RuntimeError("Failed to initialize HpfParameterConfig") from exc
        finally:
            pass

    def m_parse(self, key: str, value: object) -> ServiceResult[object]:
        """Return the canonical value for key, or an INVALID_PARAMETER error; unknown keys pass."""
        try:
            if key == HpfParamKeys.CUTOFF:
                res = DspValueValidator.s_ParseFiniteFloat(
                    value,
                    HpfConstants.MIN_CUTOFF_HZ,
                    HpfConstants.MAX_CUTOFF_HZ,
                    HpfConstants.MSG_INVALID_CUTOFF,
                )
                return ServiceResult.s_Ok(res.m_get_data()) if res.m_is_ok() else self.c_Err(res)
            if key == HpfParamKeys.Q_FACTOR:
                res = DspValueValidator.s_ParseFiniteFloat(
                    value,
                    HpfConstants.MIN_Q_FACTOR,
                    HpfConstants.MAX_Q_FACTOR,
                    HpfConstants.MSG_INVALID_Q,
                )
                return ServiceResult.s_Ok(res.m_get_data()) if res.m_is_ok() else self.c_Err(res)
            if key == HpfParamKeys.SLOPE:
                slope = HpfSlopeOrder.c_TryFromInput(value)
                if slope is None:
                    return ServiceResult.s_Err(
                        HpfConstants.MSG_INVALID_SLOPE, code=StatusCode.INVALID_PARAMETER
                    )
                return ServiceResult.s_Ok(slope.value)
            return ServiceResult.s_Ok(value)
        except Exception as exc:
            return ServiceResult.s_Err(f"HPF validation error: {exc}", StatusCode.INVALID_PARAMETER)
        finally:
            pass

    @staticmethod
    def c_Err(res: ServiceResult[float]) -> ServiceResult[object]:
        """Re-wrap a failed float parse as an object-typed error."""
        try:
            return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code())
        except Exception:
            return ServiceResult.s_Err("HPF validation error", StatusCode.INVALID_PARAMETER)
        finally:
            pass

    def m_store(self, key: str, canonical: object) -> bool:
        """Store an already-parsed canonical value; False only for a key that is not HPF's."""
        try:
            if key == HpfParamKeys.CUTOFF and isinstance(canonical, float):
                self.__m_cutoff_hz = canonical
                return True
            if key == HpfParamKeys.Q_FACTOR and isinstance(canonical, float):
                self.__m_q_factor = canonical
                return True
            if key == HpfParamKeys.SLOPE:
                slope = HpfSlopeOrder.c_TryFromInput(canonical)
                if slope is None:
                    raise ValueError(f"no slope for {canonical!r}")
                self.__m_slope = slope
                return True
            return False
        except Exception as exc:
            raise RuntimeError(f"HpfParameterConfig could not store {key}: {exc}") from exc
        finally:
            pass

    def m_get_cutoff_hz(self) -> float:
        """Return the stored target cutoff in Hz."""
        try:
            return self.__m_cutoff_hz
        except Exception:
            return HpfConstants.DEFAULT_CUTOFF_HZ
        finally:
            pass

    def m_get_slope(self) -> HpfSlopeOrder:
        """Return the stored slope."""
        try:
            return self.__m_slope
        except Exception:
            return HpfConstants.DEFAULT_SLOPE
        finally:
            pass

    def m_get_q_factor(self) -> float:
        """Return the stored (user) qFactor."""
        try:
            return self.__m_q_factor
        except Exception:
            return HpfConstants.DEFAULT_Q_FACTOR
        finally:
            pass

    def m_resolve_effective_q(self, mode: NodeConfigMode) -> float:
        """Return Butterworth Q in Basic Mode, the stored qFactor in Advanced Mode."""
        try:
            if mode == NodeConfigMode.ADVANCED:
                return self.__m_q_factor
            return HighPassSosDesigner.BUTTERWORTH_Q
        except Exception:
            return HighPassSosDesigner.BUTTERWORTH_Q
        finally:
            pass

    def m_reset_defaults(self) -> bool:
        """Restore the calibrated defaults."""
        try:
            self.__m_cutoff_hz = HpfConstants.DEFAULT_CUTOFF_HZ
            self.__m_slope = HpfConstants.DEFAULT_SLOPE
            self.__m_q_factor = HpfConstants.DEFAULT_Q_FACTOR
            return True
        except Exception:
            return False
        finally:
            pass

    def m_snapshot_params(self) -> dict[str, object]:
        """Return the canonical parameter dictionary."""
        try:
            return {
                HpfParamKeys.CUTOFF: self.__m_cutoff_hz,
                HpfParamKeys.SLOPE: self.__m_slope.value,
                HpfParamKeys.Q_FACTOR: self.__m_q_factor,
            }
        except Exception:
            return {}
        finally:
            pass
