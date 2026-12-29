"""Times the model that every setup installs, to tell how fast this computer is."""

import math

from src.dsp_core import ModelSpeedResult, ServiceResult, StatusCode
from src.dsp_inference import InferenceDeviceInfo
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice
from src.dsp_nodes.denoise.denoise_engine_factory import DenoiseEngineFactory
from src.dsp_nodes.denoise.denoise_engine_qualifier import DenoiseEngineQualifier
from src.dsp_nodes.denoise.denoise_speed_budget import DenoiseSpeedBudget
from src.dsp_nodes.denoise.denoise_speed_check import DenoiseSpeedCheck
from src.dsp_nodes.denoise.enums import DenoiseEngineId
from src.dsp_nodes.denoise.i_denoise_engine_factory import IDenoiseEngineFactory


class DenoiseYardstick:
    """DPDFNet-2 on the processor, by the same check that the real model passes at its start."""

    def __init__(
        self,
        factory: IDenoiseEngineFactory | None = None,
        speed_check: DenoiseSpeedCheck | None = None,
    ) -> None:
        """Both are replaced in tests; None: the installed model at the pace of real audio."""
        try:
            self.__m_qualifier: DenoiseEngineQualifier = DenoiseEngineQualifier(
                factory or DenoiseEngineFactory(), speed_check
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseYardstick") from exc
        finally:
            pass

    def m_measure(self) -> ServiceResult[ModelSpeedResult]:
        """Load, time and close the model; takes one to three seconds, so never on audio threads.

        An error when it is not installed or fails. A slow computer is a result, not an error.
        """
        try:
            choice = DenoiseEngineChoice(
                DenoiseEngineId.DPDFNET_2, InferenceDeviceInfo.s_Processor()
            )
            started = self.__m_qualifier.m_start(choice, DenoiseSpeedBudget())
            engine = started.m_get_data()
            if engine is not None:
                engine.m_close()
            speed = self.__m_qualifier.m_get_last_speed()
            if speed is None or not math.isfinite(speed.m_p95_ms):
                reason = started.m_get_message() or DenoiseConstants.MSG_UNSTABLE
                return ServiceResult.s_Err(reason, StatusCode.ERROR)
            return ServiceResult.s_Ok(speed, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass
