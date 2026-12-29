"""Virtual Output node (smoothed gain, ceiling cap, clip counting, headroom)."""

import numpy as np

from src.dsp_core import (
    DspBaseConstants,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import DspUnitConverter, SampleSanitizer, ScratchBuffer
from src.dsp_nodes.io_common import (
    IoNodeConstants,
    IoNodeParamKeys,
    IoNodeTelemetryKeys,
)
from src.dsp_nodes.io_common.io_level_node import IoLevelNode
from src.dsp_output_controls import CeilingCap, HeadroomMeter


class VirtualOutputNode(IoLevelNode):
    """Post-chain master gain (+-24 dB) with smoothed outputCap and hard [-1, +1] guard."""

    def __init__(
        self,
        node_id: str = NodeIds.OUTPUT,
        name: str = IoNodeConstants.DEFAULT_OUTPUT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        """Initialize VirtualOutputNode with master gain stage and ceiling cap."""
        try:
            super().__init__(
                node_id=node_id,
                name=name,
                sample_rate=sample_rate,
                implementation_status=implementation_status,
                gain_keys=IoNodeParamKeys.OUTPUT_GAIN_ALIASES,
            )
            self.__m_cap: CeilingCap = CeilingCap(
                sample_rate,
                IoNodeConstants.DEFAULT_SMOOTH_MS,
                IoNodeConstants.MSG_INVALID_CAP,
            )
            if not self.m_restore_default_parameters():
                raise RuntimeError("Failed initializing default VirtualOutputNode parameters")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing VirtualOutputNode: {exc}") from exc
        finally:
            pass

    def m_restore_default_parameters(self) -> bool:
        """Set and show the gain and output cap defaults and the default device."""
        try:
            results = [super().m_restore_default_parameters(), self.__m_cap.m_restore_defaults()]
            if not all(results):
                return False
            self.m_parameters[IoNodeParamKeys.DEST] = IoNodeConstants.DEFAULT_OUTPUT_DEST
            self.m_parameters[IoNodeParamKeys.OUTPUT_CAP] = self.__m_cap.m_get_cap_db()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_configure_parts(self) -> bool:
        """Give the present sample rate to the output cap."""
        try:
            return self.__m_cap.m_configure(self.m_sample_rate)
        except Exception:
            return False
        finally:
            pass

    def m_apply_smooth_ms(self, value: object) -> ServiceResult[float]:
        """Let the gain and the output cap glide with the same time."""
        try:
            applied = super().m_apply_smooth_ms(value)
            smooth_ms = applied.m_get_data()
            if applied.m_is_err() or smooth_ms is None:
                return applied
            if not self.__m_cap.m_set_smooth_ms(smooth_ms):
                return ServiceResult.s_Err(
                    "Output cap refused the smoothing time", StatusCode.ERROR
                )
            return applied
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_get_fallback_limit(self) -> float:
        """Return the output cap: it also holds for a faulted block."""
        try:
            return DspUnitConverter.s_DbToLinear(self.__m_cap.m_get_cap_db())
        except Exception as exc:
            raise RuntimeError(f"No fallback limit: {exc}") from exc
        finally:
            pass

    def m_get_clipped_samples(self) -> int:
        """Return cumulative sample count clipped at +-1.0 hardware boundary."""
        try:
            return self.__m_cap.m_get_total_clipped()
        except Exception:
            return 0
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free check of m_set_parameter: a batch is checked before any is set."""
        try:
            if param_name != IoNodeParamKeys.OUTPUT_CAP:
                return super().m_validate_parameter(param_name, value)
            parsed = self.__m_cap.m_validate_cap_db(value)
            if parsed.m_is_err() or parsed.m_get_data() is None:
                return ServiceResult.s_Err(parsed.m_get_message(), parsed.m_get_code(), False)
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.INVALID_PARAMETER, False)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply master gain, outputCap ceiling, gainSmoothMs, or dest."""
        try:
            if param_name != IoNodeParamKeys.OUTPUT_CAP:
                return super().m_set_parameter(param_name, value)
            cap_res = self.__m_cap.m_set_cap_db(value)
            cap_db = cap_res.m_get_data()
            if cap_res.m_is_err() or cap_db is None:
                return ServiceResult.s_Err(cap_res.m_get_message(), cap_res.m_get_code(), False)
            return super().m_set_parameter(param_name, cap_db)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed setting VirtualOutput parameter: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset clip counter and snap smoothers cleanly."""
        try:
            base_ok = super().m_reset()
            return self.__m_cap.m_reset() and base_ok
        except Exception:
            return False
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Apply smoothed master gain, enforce outputCap & +-1.0 guard, emit telemetry."""
        try:
            block_length = int(audio_buffer.shape[0])
            if block_length <= 0:
                return audio_buffer
            self.m_out_buf = ScratchBuffer.s_Ensure(self.m_out_buf, block_length)
            SampleSanitizer.s_SanitizeInto(audio_buffer, self.m_out_buf)
            if not self.m_gain.m_process_inplace(self.m_out_buf, block_length):
                raise RuntimeError("GainStage.m_process_inplace reported failure")
            if not self.__m_cap.m_process_inplace(self.m_out_buf, block_length):
                raise RuntimeError("CeilingCap.m_process_inplace reported failure")

            headroom_db = HeadroomMeter.s_HeadroomDb(self.m_out_buf, block_length)
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.GAIN_DB, self.m_gain.m_get_gain_db()
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.OUTPUT_CAP_DBFS, self.__m_cap.m_get_cap_db()
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.GAIN_SMOOTH_MS, self.m_gain.m_get_smooth_ms()
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.CLIPPED_SAMPLES,
                float(self.__m_cap.m_get_total_clipped()),
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.IS_CLIPPING, self.__m_cap.m_get_last_clip_hits() > 0
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.CAP_ENGAGED, self.__m_cap.m_get_last_cap_hits() > 0
            )
            self.m_telemetry.m_set_custom_metric(
                IoNodeTelemetryKeys.HEADROOM_DB,
                round(headroom_db, DspBaseConstants.TELEMETRY_DECIMALS),
            )
            return self.m_out_buf[:block_length]
        except Exception as exc:
            raise RuntimeError(f"VirtualOutputNode processing failed: {exc}") from exc
        finally:
            pass
