"""Builds the engine of a choice."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    InferenceDevice,
    InworldChildProcess,
)
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice
from src.dsp_nodes.denoise.denoise_engine_planner import DenoiseEnginePlanner
from src.dsp_nodes.denoise.dpdf_net_engine import DpdfNetEngine
from src.dsp_nodes.denoise.enums import DenoiseEngineId
from src.dsp_nodes.denoise.fast_enhancer_engine import FastEnhancerEngine
from src.dsp_nodes.denoise.i_denoise_engine_factory import IDenoiseEngineFactory
from src.dsp_nodes.denoise.inworld_engine import InworldEngine
from src.dsp_nodes.denoise.mlx_inworld_engine import MlxInworldEngine


class DenoiseEngineFactory(IDenoiseEngineFactory):
    """Never downloads anything: a missing model is an error with a reason."""

    def __init__(self, planner: DenoiseEnginePlanner | None = None) -> None:
        """planner says where a model's verified file is; None looks on the real PC."""
        try:
            self.__m_planner: DenoiseEnginePlanner = planner or DenoiseEnginePlanner()
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseEngineFactory") from exc
        finally:
            pass

    def m_create(self, choice: DenoiseEngineChoice) -> ServiceResult[DenoiseEngine]:
        """Build (not start) the engine of a choice."""
        try:
            engine_id = choice.m_engine_id
            if choice.m_device.m_kind == InferenceDevice.APPLE_GPU:
                return ServiceResult.s_Ok(MlxInworldEngine())
            if engine_id == DenoiseEngineId.INWORLD:
                child = InworldChildProcess(cuda_index=choice.m_device.m_cuda_index)
                return ServiceResult.s_Ok(InworldEngine(child))
            facts = DenoiseConstants.MODELS.get(engine_id)
            if facts is None:
                return ServiceResult.s_Err(
                    f"{DenoiseConstants.MSG_INVALID_VALUE}: {engine_id}", StatusCode.ERROR
                )
            path = self.__m_planner.m_model_path(engine_id.value)
            if path.m_is_err():
                return ServiceResult.s_Err(path.m_get_message(), StatusCode.ERROR)
            file = str(path.m_get_data())
            if facts.m_is_processor_only:
                return ServiceResult.s_Ok(DpdfNetEngine(file))
            return ServiceResult.s_Ok(
                FastEnhancerEngine(file, facts.m_hop_samples, choice.m_device)
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass
