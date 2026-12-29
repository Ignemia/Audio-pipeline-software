"""Composition helper registering the wiring, audition and node routes."""

from src.api import (
    ApiRouter,
    AuditionController,
    GraphController,
    NodeController,
    SpeakerCaptureSwitch,
)
from src.audio import AudioEngineService
from src.config import PipelineStateStoreService, RuntimeEnvironmentPolicy
from src.dsp_graph import AudioPipelineService


class GraphApiWiring:
    """All changes of the live nodes run on the engine's audio worker."""

    @staticmethod
    def s_Register(
        router: ApiRouter,
        pipeline: AudioPipelineService,
        engine: AudioEngineService,
        state_store: PipelineStateStoreService,
        env_policy: RuntimeEnvironmentPolicy,
    ) -> bool:
        """Register the graph, audition and node controllers."""
        try:
            graph = pipeline.m_get_graph()
            executor = engine.m_get_command_executor()
            capture = SpeakerCaptureSwitch(engine, pipeline)
            controllers = (
                GraphController(graph, env_policy, executor, capture, state_store),
                AuditionController(graph, pipeline, env_policy, executor, capture, state_store),
                NodeController(graph, env_policy, executor, capture, state_store),
            )
            return all(controller.m_register_routes(router) for controller in controllers)
        except Exception:
            return False
        finally:
            pass
