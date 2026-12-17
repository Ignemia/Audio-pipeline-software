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
from src.dsp_core import ServiceResult
from src.dsp_graph import AudioPipelineService
from tools.model_fetcher import SileroModelFetcher


class SpeechGateApiWiring:
    """Binds the explicit model download (reloading detectors when done) and the hook routes."""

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

        The detector reload after a download runs through the DSP command executor, so the DSP
        thread stays the only writer of node state.
        """
        try:
            downloads = ModelDownloadService(
                fetch_fn,
                model_path,
                on_complete=lambda: (
                    executor.m_execute(
                        lambda: ServiceResult.s_Ok(pipeline.m_reload_voice_models())
                    ).m_get_data()
                    or 0
                ),
            )
            models_ok = ModelController(downloads).m_register_routes(router)
            return VadHookController(hook).m_register_routes(router) and models_ok
        except Exception:
            return False
        finally:
            pass
