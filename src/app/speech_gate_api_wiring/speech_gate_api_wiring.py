"""Composition helper registering the speech gate model and VAD hook routes."""

from collections.abc import Callable
from functools import partial
from pathlib import Path

from src.api import (
    ApiRouter,
    ModelController,
    ModelDownloadService,
    ModelDownloadSource,
    VadHookBroadcasterService,
    VadHookController,
)
from src.audio import AudioEngineService, INodeCommandExecutor
from src.dsp_core import IVoiceActivitySource, ServiceResult, StatusCode
from src.dsp_graph import AudioPipelineService
from src.dsp_inference import ModelAssetCatalog, ModelAssetId, PinnedModelFetcher
from src.dsp_nodes.speech_gate import VadBackendId


class SpeechGateApiWiring:
    """Binds the explicit model download (reloading detectors when done) and the hook routes."""

    RELOAD_TIMEOUT_S: float = 5.0

    @staticmethod
    def s_GetLiveSources(
        pipeline: AudioPipelineService, engine: AudioEngineService
    ) -> list[IVoiceActivitySource]:
        """Return the speech sources, or none while a stopping DSP worker still owns them.

        The broadcaster releases sources that vanish, so a worker that is stuck in its last
        block cannot keep an external push-to-talk key pressed (KD-026). While the engine is
        starting, the worker already runs and its first decisions count (KD-037).
        """
        try:
            executor = engine.m_get_command_executor()
            if not engine.m_get_status().m_is_live() and executor.m_is_attached():
                return []
            return pipeline.m_get_voice_activity_sources()
        except Exception:
            return []
        finally:
            pass

    @staticmethod
    def s_BuildHook(
        pipeline: AudioPipelineService, engine: AudioEngineService
    ) -> VadHookBroadcasterService:
        """Create the push-to-talk broadcaster over the live speech sources."""
        try:
            return VadHookBroadcasterService(
                lambda: SpeechGateApiWiring.s_GetLiveSources(pipeline, engine)
            )
        except Exception as exc:
            raise RuntimeError(f"Failed building the VAD hook: {exc}") from exc
        finally:
            pass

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
        fetch_model: Callable[[Path], ServiceResult[str]] | None = None,
        model_path: str | None = None,
    ) -> bool:
        """Register GET/POST /api/models/silero* and the /api/hooks/vad status and test routes.

        After a download the detector is built on the download thread; only the swap runs through
        the DSP command executor, so audio keeps flowing and node state has one writer.
        """
        try:
            fetcher = PinnedModelFetcher()
            sources: dict[str, ModelDownloadSource] = {}
            for spec in ModelAssetCatalog.s_All():
                if spec.m_model_id != ModelAssetId.SILERO:
                    sources[spec.m_model_id] = ModelDownloadSource(partial(fetcher.m_fetch, spec))
                    continue
                sources[spec.m_model_id] = ModelDownloadSource(  # never without its licence
                    fetch_model or partial(fetcher.m_fetch_license_first, spec),
                    model_path or "",
                    lambda: SpeechGateApiWiring.s_ReloadDetectors(pipeline, executor),
                )
            downloads = ModelDownloadService(sources)
            models_ok = ModelController(downloads).m_register_routes(router)
            return VadHookController(hook).m_register_routes(router) and models_ok
        except Exception:
            return False
        finally:
            pass
