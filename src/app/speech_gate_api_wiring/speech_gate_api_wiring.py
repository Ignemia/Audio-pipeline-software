"""Composition helper registering the speech gate model and VAD hook routes."""

from collections.abc import Callable
from pathlib import Path

from src.api import (
    ApiRouter,
    ModelController,
    ModelDownloadService,
    VadHookBroadcasterService,
    VadHookController,
)
from src.audio import INodeCommandExecutor
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioPipelineService
from src.dsp_nodes.speech_gate import VadBackendId
from tools.model_fetcher import SileroModelFetcher


class SpeechGateApiWiring:
    """Binds the explicit model download (reloading detectors when done) and the hook routes."""

    RELOAD_TIMEOUT_S: float = 5.0

    @staticmethod
    def s_ReloadDetectors(
        pipeline: AudioPipelineService, executor: INodeCommandExecutor
    ) -> ServiceResult[bool]:
        """Load detectors on the calling thread, then swap them in on the DSP thread."""
        try:
            prepared = pipeline.m_prepare_voice_models(VadBackendId.SILERO_ONNX.value)
            return executor.m_execute(
                lambda: pipeline.m_reload_voice_models(prepared),
                SpeechGateApiWiring.RELOAD_TIMEOUT_S,
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Detector reload failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    @staticmethod
    def s_Register(
        router: ApiRouter,
        pipeline: AudioPipelineService,
        hook: VadHookBroadcasterService,
        executor: INodeCommandExecutor,
        fetch_fn: Callable[[Path], ServiceResult[str]] = SileroModelFetcher.s_FetchModelAndLicense,
        model_path: str | None = None,
    ) -> bool:
        """Register GET/POST /api/models/silero* and the /api/hooks/vad status and test routes.

        After a download the detector is built on the download thread; only the swap runs through
        the DSP command executor, so audio keeps flowing and node state has one writer.
        """
        try:
            downloads = ModelDownloadService(
                fetch_fn,
                model_path,
                on_complete=lambda: SpeechGateApiWiring.s_ReloadDetectors(pipeline, executor),
            )
            models_ok = ModelController(downloads).m_register_routes(router)
            return VadHookController(hook).m_register_routes(router) and models_ok
        except Exception:
            return False
        finally:
            pass
