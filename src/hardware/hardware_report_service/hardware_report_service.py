"""Reads the parts once in the background and reports tier, fits and warnings."""

from collections.abc import Callable

from src.common import WorkerThread
from src.diagnostics import FirstErrorLog, RuntimeEventCategory, RuntimeLog
from src.dsp_core import ModelSpeedResult, NodeIds, ServiceResult
from src.dsp_inference import InferenceDeviceInfo
from src.dsp_nodes.denoise import DenoiseConstants, DenoiseEngineId, DenoiseModelMatrix
from src.hardware.enums import (
    FigureBasis,
    HardwareWarningId,
    ModelFit,
    ReportState,
)
from src.hardware.hardware_constants import HardwareConstants
from src.hardware.hardware_fact_reader import HardwareFactReader
from src.hardware.hardware_facts import HardwareFacts
from src.hardware.model_fit_judge import ModelFitJudge
from src.hardware.model_fit_result import ModelFitResult
from src.hardware.pc_tier_judge import PcTierJudge


class HardwareReportService:
    """Neither the start nor the audio waits for it; nothing leaves the computer.

    The facts are one object that is swapped in whole and are stored before the state, which a
    request reads first: READY never comes with empty facts, and no lock is needed.
    """

    def __init__(
        self,
        reader: HardwareFactReader,
        read_speeds: Callable[[], tuple[ModelSpeedResult, ...]],
    ) -> None:
        """read_speeds gives what AI Denoise measured when it loaded its models."""
        try:
            self.__m_reader: HardwareFactReader = reader
            self.__m_read_speeds: Callable[[], tuple[ModelSpeedResult, ...]] = read_speeds
            self.__m_facts: HardwareFacts = HardwareFacts()
            self.__m_state: ReportState = ReportState.CHECKING
            # a page asks again and again: each kind of error is logged once
            self.__m_errors: FirstErrorLog = FirstErrorLog(RuntimeEventCategory.LIFECYCLE)
            self.__m_thread: WorkerThread = WorkerThread(
                HardwareConstants.THREAD_NAME, self.m_check
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize HardwareReportService") from exc
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Read the parts on a thread of its own and return at once."""
        try:
            return self.__m_thread.m_start()
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), data=False)
        finally:
            pass

    def m_check(self) -> bool:
        """Read the parts now; an error leaves everything unknown."""
        try:
            self.__m_facts = self.__m_reader.m_read()
            self.__m_state = ReportState.READY
            return True
        except Exception as exc:
            self.__m_state = ReportState.FAILED
            RuntimeLog.s_Error(HardwareConstants.MSG_READ_FAILED, exc=exc)
            return True  # reported; the thread has nothing to add
        finally:
            pass

    def __m_judge_models(self, facts: HardwareFacts) -> list[ModelFitResult]:
        """Judge every model on every device that may run it."""
        try:
            speeds = self.__m_read_speeds()
            fast_cores = facts.m_processor.m_fast_cores
            return [
                ModelFitJudge.s_Judge(model.value, device, fast_cores, speeds)
                for device in (InferenceDeviceInfo.s_Processor(), *(facts.m_graphics or ()))
                for model in DenoiseModelMatrix.s_ModelsFor(device)
            ]
        except Exception as exc:
            self.__m_errors.m_report(HardwareConstants.MSG_JUDGE_FAILED, exc)
            return []
        finally:
            pass

    @staticmethod
    def c_ListWarnings(fits: list[ModelFitResult], memory_mb: int) -> list[dict[str, object]]:
        """Return the warnings, the most severe first; they never change a choice."""
        try:
            warnings: list[dict[str, object]] = []
            for warning_id, fit in (
                (HardwareWarningId.MODEL_TOO_SLOW, ModelFit.TOO_SLOW),
                (HardwareWarningId.MODEL_TIGHT, ModelFit.TIGHT),
            ):
                for item in fits:
                    if item.m_fit != fit:
                        continue
                    numbers = {"limit_ms": DenoiseConstants.SPEED_LIMIT_P95_MS}
                    if item.m_p95_ms is not None:
                        numbers["p95_ms"] = item.m_p95_ms
                    warnings.append(
                        HardwareReportService.c_Warning(
                            warning_id, item.m_basis, numbers, item.m_model, item.m_device
                        )
                    )
            memory_gb = memory_mb / HardwareConstants.MB_PER_GB
            enough_gb = HardwareConstants.LOW_RAM_GB * HardwareConstants.USABLE_RAM_SHARE
            if 0 < memory_gb < enough_gb:
                numbers = {"memory_gb": round(memory_gb, 1)}
                warnings.append(
                    HardwareReportService.c_Warning(
                        HardwareWarningId.LOW_RAM, FigureBasis.MEASURED, numbers
                    )
                )
            return warnings
        except Exception as exc:
            RuntimeLog.s_Error(HardwareConstants.MSG_WARNINGS_FAILED, exc=exc)
            return []
        finally:
            pass

    @staticmethod
    def c_Warning(
        warning_id: HardwareWarningId,
        basis: FigureBasis,
        numbers: dict[str, float],
        model: str = "",
        device: str = "",
    ) -> dict[str, object]:
        """Return the API form of one warning; the page has the words."""
        try:
            return {
                "id": warning_id.value,
                "node_id": NodeIds.DENOISE if model else "",
                "model": model,
                "device": device,
                "basis": basis.value,
                "numbers": numbers,
            }
        except Exception:
            return {}
        finally:
            pass

    def m_get_report(self) -> dict[str, object]:
        """Return the answer of GET /api/hardware."""
        try:
            state = self.__m_state  # first: the thread stores it after the facts
            facts = self.__m_facts
            processor = facts.m_processor
            fits = self.__m_judge_models(facts) if state == ReportState.READY else []
            measured = {
                item.m_model: item.m_fit
                for item in fits
                if item.m_basis == FigureBasis.MEASURED
            }
            processor_rating = PcTierJudge.s_RateProcessor(
                processor.m_name, measured.get(DenoiseEngineId.DPDFNET_8, ModelFit.UNKNOWN)
            )
            graphics_rating = PcTierJudge.s_RateGraphics(facts.m_graphics)
            memory_rating = PcTierJudge.s_RateMemory(facts.m_memory_mb)
            return {
                "state": state.value,
                "tier": PcTierJudge.s_Judge(
                    processor_rating, graphics_rating, memory_rating
                ).value,
                "processor": {
                    "name": processor.m_name,
                    "cores": processor.m_cores,
                    "fast_cores": processor.m_fast_cores,
                    "threads": processor.m_threads,
                    "rating": processor_rating.value,
                },
                "graphics": [
                    {
                        "key": card.m_key,
                        "name": card.m_name,
                        "memory_mb": card.m_memory_mb,
                        "used_by_games": card.m_is_game_card,
                    }
                    for card in facts.m_graphics or ()
                ],
                "graphics_rating": graphics_rating.value,
                "memory_mb": facts.m_memory_mb,
                "memory_rating": memory_rating.value,
                "fits": [item.m_to_dict() for item in fits],
                "warnings": self.c_ListWarnings(fits, facts.m_memory_mb),
            }
        except Exception as exc:
            raise RuntimeError("The hardware report failed") from exc
        finally:
            pass
