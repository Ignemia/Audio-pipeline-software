"""Makes the hardware report of the parts and the measured speeds."""

from collections.abc import Callable

from src.diagnostics import FirstErrorLog, RuntimeEventCategory, RuntimeLog
from src.dsp_core import ModelSpeedResult
from src.dsp_inference import InferenceDeviceInfo
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseEngineId, DenoiseModelMatrix
from src.hardware.enums import FigureBasis, HardwareWarningId, ModelFit, ReportState
from src.hardware.hardware_constants import HardwareConstants
from src.hardware.hardware_facts import HardwareFacts
from src.hardware.hardware_report import HardwareReport
from src.hardware.hardware_report_keys import HardwareReportKeys
from src.hardware.hardware_warning import HardwareWarning
from src.hardware.model_fit_judge import ModelFitJudge
from src.hardware.model_fit_result import ModelFitResult
from src.hardware.pc_tier_judge import PcTierJudge


class HardwareReportBuilder:
    """Rates the parts, judges the models and lists the warnings; it changes no choice."""

    def __init__(self, read_speeds: Callable[[], tuple[ModelSpeedResult, ...]]) -> None:
        """read_speeds gives what AI Denoise measured when it loaded its models."""
        try:
            self.__m_read_speeds: Callable[[], tuple[ModelSpeedResult, ...]] = read_speeds
            # a page asks again and again: each kind of error is logged once
            self.__m_errors: FirstErrorLog = FirstErrorLog(RuntimeEventCategory.LIFECYCLE)
        except Exception as exc:
            raise RuntimeError("Failed to initialize HardwareReportBuilder") from exc
        finally:
            pass

    def m_build(self, state: ReportState, facts: HardwareFacts) -> HardwareReport:
        """Return the report; the models are judged only when the parts are known."""
        try:
            fits = self.__m_judge_models(facts) if state == ReportState.READY else ()
            measured = {
                item.m_model: item.m_fit
                for item in fits
                if item.m_basis == FigureBasis.MEASURED
            }
            processor_rating = PcTierJudge.s_RateProcessor(
                facts.m_processor.m_name,
                measured.get(DenoiseEngineId.DPDFNET_8, ModelFit.UNKNOWN),
            )
            graphics_rating = PcTierJudge.s_RateGraphics(facts.m_graphics)
            memory_rating = PcTierJudge.s_RateMemory(facts.m_memory_mb)
            return HardwareReport(
                m_state=state,
                m_facts=facts,
                m_tier=PcTierJudge.s_Judge(processor_rating, graphics_rating, memory_rating),
                m_processor_rating=processor_rating,
                m_graphics_rating=graphics_rating,
                m_memory_rating=memory_rating,
                m_fits=fits,
                m_warnings=self.c_ListWarnings(fits, facts.m_memory_mb),
            )
        except Exception as exc:
            raise RuntimeError("The hardware report cannot be made") from exc
        finally:
            pass

    def __m_judge_models(self, facts: HardwareFacts) -> tuple[ModelFitResult, ...]:
        """Judge every model on every device that may run it."""
        try:
            speeds = self.__m_read_speeds()
            fast_cores = facts.m_processor.m_fast_cores
            return tuple(
                ModelFitJudge.s_Judge(model.value, device, fast_cores, speeds)
                for device in (InferenceDeviceInfo.s_Processor(), *(facts.m_graphics or ()))
                for model in DenoiseModelMatrix.s_ModelsFor(device)
            )
        except Exception as exc:
            self.__m_errors.m_report(HardwareConstants.MSG_JUDGE_FAILED, exc)
            return ()
        finally:
            pass

    @staticmethod
    def c_ListWarnings(
        fits: tuple[ModelFitResult, ...], memory_mb: int
    ) -> tuple[HardwareWarning, ...]:
        """Return the warnings, the most severe first."""
        try:
            warnings = [
                HardwareReportBuilder.c_WarnOfModel(warning_id, item)
                for warning_id, fit in (
                    (HardwareWarningId.MODEL_FAILED, ModelFit.FAILED),
                    (HardwareWarningId.MODEL_TOO_SLOW, ModelFit.TOO_SLOW),
                    (HardwareWarningId.MODEL_TIGHT, ModelFit.TIGHT),
                )
                for item in fits
                if item.m_fit == fit
            ]
            memory_gb = memory_mb / HardwareConstants.MB_PER_GB
            enough_gb = HardwareConstants.LOW_RAM_GB * HardwareConstants.USABLE_RAM_SHARE
            if 0 < memory_gb < enough_gb:
                numbers = {HardwareReportKeys.MEMORY_GB: round(memory_gb, 1)}
                warnings.append(
                    HardwareWarning(HardwareWarningId.LOW_RAM, FigureBasis.MEASURED, numbers)
                )
            return tuple(warnings)
        except Exception as exc:
            RuntimeLog.s_Error(HardwareConstants.MSG_WARNINGS_FAILED, exc=exc)
            return ()
        finally:
            pass

    @staticmethod
    def c_WarnOfModel(warning_id: HardwareWarningId, fit: ModelFitResult) -> HardwareWarning:
        """Return the warning about one model, with its time when there is one."""
        try:
            numbers = {HardwareReportKeys.LIMIT_MS: DenoiseConstants.SPEED_LIMIT_P95_MS}
            if fit.m_p95_ms is not None:
                numbers[HardwareReportKeys.P95_MS] = fit.m_p95_ms
            return HardwareWarning(warning_id, fit.m_basis, numbers, fit.m_model, fit.m_device)
        except Exception as exc:
            raise RuntimeError("The warning about a model cannot be made") from exc
        finally:
            pass
