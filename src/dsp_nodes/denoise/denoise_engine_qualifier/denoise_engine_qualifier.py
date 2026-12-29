"""Decides whether one model on one device is good enough to carry the voice."""

import math

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceDevice, InferenceDeviceInfo
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice
from src.dsp_nodes.denoise.denoise_output_check import DenoiseOutputCheck
from src.dsp_nodes.denoise.denoise_speed_budget import DenoiseSpeedBudget
from src.dsp_nodes.denoise.denoise_speed_check import DenoiseSpeedCheck
from src.dsp_nodes.denoise.i_denoise_engine_factory import IDenoiseEngineFactory


class DenoiseEngineQualifier:
    """Starts an engine, times it, and compares its sound on kinds of chips that are new."""

    def __init__(
        self, factory: IDenoiseEngineFactory, speed_check: DenoiseSpeedCheck | None = None
    ) -> None:
        """factory builds the engine under test and the reference on the processor.

        speed_check replaces the paced startup timer in tests.
        """
        try:
            self.__m_factory: IDenoiseEngineFactory = factory
            self.__m_speed_check: DenoiseSpeedCheck = speed_check or DenoiseSpeedCheck()
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseEngineQualifier") from exc
        finally:
            pass

    def m_start(
        self, choice: DenoiseEngineChoice, budget: DenoiseSpeedBudget | None
    ) -> ServiceResult[DenoiseEngine]:
        """Start one choice, time it, and compare its sound on kinds of chips that are new.

        budget None: it is not timed.
        """
        engine: DenoiseEngine | None = None
        try:
            created = self.__m_factory.m_create(choice)
            engine = created.m_get_data()
            if created.m_is_err() or engine is None:
                return created.m_as_error()
            checked = engine.m_start()
            if checked.m_is_ok() and budget is not None:
                checked = self.__m_check_speed(engine, budget)
            if checked.m_is_ok() and choice.m_device.m_kind == InferenceDevice.NPU:
                checked = self.__m_check_output(engine, choice)
            if checked.m_is_ok() and not engine.m_reset():
                checked = ServiceResult.s_Err(
                    DenoiseConstants.MSG_UNSTABLE, StatusCode.ERROR, False
                )
            if checked.m_is_err():
                engine.m_close()
                return ServiceResult.s_Err(
                    checked.m_get_message() or DenoiseConstants.MSG_UNSTABLE, StatusCode.ERROR
                )
            return ServiceResult.s_Ok(engine, "")
        except Exception as exc:
            if engine is not None:
                engine.m_close()
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def __m_check_speed(
        self, engine: DenoiseEngine, budget: DenoiseSpeedBudget
    ) -> ServiceResult[bool]:
        """Time the engine; the error says why it is too slow for this computer."""
        try:
            check = self.__m_speed_check
            p95_ms = check.m_measure(engine, budget)
            if check.s_IsFastEnough(p95_ms, budget):
                return ServiceResult.s_Ok(True, "")
            if not math.isfinite(p95_ms):
                return ServiceResult.s_Err(DenoiseConstants.MSG_UNSTABLE, StatusCode.ERROR, False)
            message = DenoiseConstants.MSG_TOO_SLOW.format(ms=p95_ms, limit=budget.m_limit_ms)
            return ServiceResult.s_Err(message, StatusCode.ERROR, False)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def __m_check_output(
        self, engine: DenoiseEngine, choice: DenoiseEngineChoice
    ) -> ServiceResult[bool]:
        """Compare the engine with the processor; the error says why it cannot be trusted."""
        reference: DenoiseEngine | None = None
        try:
            processor = InferenceDeviceInfo.s_Processor()
            created = self.__m_factory.m_create(DenoiseEngineChoice(choice.m_engine_id, processor))
            reference = created.m_get_data()
            if created.m_is_err() or reference is None:
                return created.m_as_error(False)
            started = reference.m_start()
            if started.m_is_err():
                return started
            return DenoiseOutputCheck().m_matches(engine, reference)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            if reference is not None:
                reference.m_close()
