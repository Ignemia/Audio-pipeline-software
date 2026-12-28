"""Builds the engines, in the order that the planner works out."""

from collections.abc import Callable

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    InferenceDevice,
    InferenceDeviceCatalog,
    InworldRuntimeState,
    ModelAssetId,
    ModelAssetLocator,
)
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice
from src.dsp_nodes.denoise.denoise_engine_planner import DenoiseEnginePlanner
from src.dsp_nodes.denoise.denoise_model_matrix import DenoiseModelMatrix
from src.dsp_nodes.denoise.denoise_speed_check import DenoiseSpeedCheck
from src.dsp_nodes.denoise.dpdf_net_engine import DpdfNetEngine
from src.dsp_nodes.denoise.enums import DenoiseEngineId
from src.dsp_nodes.denoise.fast_enhancer_engine import FastEnhancerEngine
from src.dsp_nodes.denoise.i_denoise_engine_factory import IDenoiseEngineFactory
from src.dsp_nodes.denoise.inworld_engine import InworldEngine
from src.dsp_nodes.denoise.mlx_inworld_engine import MlxInworldEngine


class DenoiseEngineFactory(IDenoiseEngineFactory):
    """Never downloads anything: a missing model is an error with a reason."""

    MODEL_IDS: tuple[str, ...] = tuple(
        item.value for item in ModelAssetId if item != ModelAssetId.SILERO
    )

    def __init__(
        self,
        devices: InferenceDeviceCatalog | None = None,
        locator: ModelAssetLocator | None = None,
        inworld_state: Callable[[], InworldRuntimeState] | None = None,
    ) -> None:
        """Tests pass scripted parts; None uses the real PC."""
        try:
            self.__m_planner: DenoiseEnginePlanner = DenoiseEnginePlanner(
                devices, locator, inworld_state
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseEngineFactory") from exc
        finally:
            pass

    def m_plan(self, model: str, device: str) -> ServiceResult[tuple[DenoiseEngineChoice, ...]]:
        """Return what to try at startup, best first (see DenoiseEnginePlanner)."""
        try:
            return self.__m_planner.m_plan(model, device)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_create(self, choice: DenoiseEngineChoice) -> ServiceResult[DenoiseEngine]:
        """Build (not start) the engine of a choice."""
        try:
            engine_id = choice.m_engine_id
            if choice.m_device.m_kind == InferenceDevice.APPLE_GPU:
                return ServiceResult.s_Ok(MlxInworldEngine())
            if engine_id == DenoiseEngineId.INWORLD:
                return ServiceResult.s_Ok(InworldEngine(cuda_index=choice.m_device.m_cuda_index))
            path = self.__m_planner.m_model_path(engine_id.value)
            if path.m_is_err():
                return ServiceResult.s_Err(path.m_get_message(), StatusCode.ERROR)
            file = str(path.m_get_data())
            if DenoiseModelMatrix.s_IsProcessorModel(engine_id.value):
                return ServiceResult.s_Ok(DpdfNetEngine(file))
            is_small_model = engine_id == DenoiseEngineId.FASTENHANCER_S
            hop = (
                DenoiseConstants.FASTENHANCER_S_HOP
                if is_small_model
                else DenoiseConstants.FASTENHANCER_M_HOP
            )
            return ServiceResult.s_Ok(FastEnhancerEngine(file, hop, choice.m_device))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_create_speed_check(self) -> DenoiseSpeedCheck:
        """Return the startup timer."""
        try:
            return DenoiseSpeedCheck()
        except Exception as exc:
            raise RuntimeError("Failed to create the speed check") from exc
        finally:
            pass
