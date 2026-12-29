"""Decides whether one model on one device is good enough to carry the voice."""

import math

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceDevice, InferenceDeviceInfo
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice
from src.dsp_nodes.denoise.denoise_output_check import DenoiseOutputCheck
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
        self, choice: DenoiseEngineChoice, is_preview: bool
    ) -> ServiceResult[DenoiseEngine]:
        """Start one choice, time it, and compare its sound on kinds of chips that are new."""
        engine: DenoiseEngine | None = None
        try:
            created = self.__m_factory.m_create(choice)
            engine = created.m_get_data()
            if created.m_is_err() or engine is None:
                return ServiceResult.s_Err(created.m_get_message(), StatusCode.ERROR)
            started = engine.m_start()
            problem = started.m_get_message() if started.m_is_err() else ""
            if not problem and not is_preview:
                problem = self.__m_check_speed(engine)
            if not problem and choice.m_device.m_kind == InferenceDevice.NPU:
                problem = self.__m_check_output(engine, choice)
            if not problem and not engine.m_reset():
                problem = DenoiseConstants.MSG_UNSTABLE
            if problem:
                engine.m_close()
                return ServiceResult.s_Err(problem, StatusCode.ERROR)
            return ServiceResult.s_Ok(engine, "")
        except Exception as exc:
            if engine is not None:
                engine.m_close()
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def __m_check_speed(self, engine: DenoiseEngine) -> str:
        """Return why the engine is too slow for this computer, or an empty string."""
        try:
            check = self.__m_speed_check
            p95_ms = check.m_measure(engine)
            if check.s_IsFastEnough(p95_ms):
                return ""
            if not math.isfinite(p95_ms):
                return DenoiseConstants.MSG_UNSTABLE
            return DenoiseConstants.MSG_TOO_SLOW.format(
                ms=p95_ms, limit=DenoiseConstants.SPEED_LIMIT_P95_MS
            )
        except Exception as exc:
            return str(exc)
        finally:
            pass

    def __m_check_output(self, engine: DenoiseEngine, choice: DenoiseEngineChoice) -> str:
        """Return why the engine cannot be trusted, or an empty string."""
        reference: DenoiseEngine | None = None
        try:
            processor = InferenceDeviceInfo.s_Processor()
            created = self.__m_factory.m_create(DenoiseEngineChoice(choice.m_engine_id, processor))
            reference = created.m_get_data()
            if created.m_is_err() or reference is None:
                return created.m_get_message()
            started = reference.m_start()
            if started.m_is_err():
                return started.m_get_message()
            compared = DenoiseOutputCheck().m_matches(engine, reference)
            return compared.m_get_message() if compared.m_is_err() else ""
        except Exception as exc:
            return str(exc)
        finally:
            if reference is not None:
                reference.m_close()
