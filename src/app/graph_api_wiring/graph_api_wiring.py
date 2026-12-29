"""Composition helper registering the wiring, audition and node routes."""

from src.api import (
    ApiRouter,
    AuditionController,
    GraphController,
    NodeController,
    SpeakerCaptureSwitch,
)
from src.app.launcher_constants import LauncherConstants
from src.audio import AudioEngineService
from src.config import ISettingsDocumentStore, RuntimeEnvironmentPolicy
from src.diagnostics import RuntimeLog
from src.dsp_graph import AudioGraphService, AudioPipelineService


class GraphApiWiring:
    """All changes of the live nodes run on the engine's audio worker."""

    @staticmethod
    def s_Register(
        router: ApiRouter,
        graph: AudioGraphService,
        pipeline: AudioPipelineService,
        engine: AudioEngineService,
        state_store: ISettingsDocumentStore,
        env_policy: RuntimeEnvironmentPolicy,
    ) -> bool:
        """Register the graph, audition and node controllers."""
        try:
            executor = engine.m_get_command_executor()
            capture = SpeakerCaptureSwitch(engine, pipeline)
            controllers = (
                GraphController(graph, env_policy, executor, capture, state_store),
                AuditionController(graph, pipeline, env_policy, executor, capture, state_store),
                NodeController(graph, env_policy, executor, capture, state_store),
            )
            return all(controller.m_register_routes(router) for controller in controllers)
        except Exception as exc:
            RuntimeLog.s_Error(LauncherConstants.MSG_API_ROUTES_ERR, exc=exc)
            return False
        finally:
            pass
