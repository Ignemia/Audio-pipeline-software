"""Composition helper registering the settings routes and the first-start profiles."""

import threading
from collections.abc import Callable

from src.api import ApiRouter, ProfileController, SettingsController
from src.config import (
    PipelineStateStoreService,
    RuntimeEnvironmentPolicy,
    SettingsRuntimeHydrator,
    UsageProfileService,
)
from src.dsp_core import DspBaseConstants
from src.dsp_graph import AudioGraphService


class SettingsApiWiring:
    """Profiles go through the same checks as an imported settings file."""

    @staticmethod
    def s_DelayMs(graph: AudioGraphService, state_store: PipelineStateStoreService) -> float:
        """Return how long the nodes in use hold the voice back, in ms (without sound devices)."""
        try:
            document = state_store.m_get_document_snapshot()
            samples = 0
            for node_id in document.m_get_active_nodes():
                node = graph.m_get_node(node_id).m_get_data()
                report = getattr(node, "m_get_latency_samples", None)
                if node is not None and node.m_is_enabled() and callable(report):
                    samples += int(report())
            rate = document.m_get_global_settings().m_sample_rate
            return round(samples * 1000.0 / (rate or DspBaseConstants.DEFAULT_SAMPLE_RATE), 1)
        except Exception:
            return 0.0
        finally:
            pass

    @staticmethod
    def s_Register(
        router: ApiRouter,
        state_store: PipelineStateStoreService,
        hydrator: SettingsRuntimeHydrator,
        graph: AudioGraphService,
        env_policy: RuntimeEnvironmentPolicy,
        on_hydrated: Callable[[], bool],
        write_lock: threading.RLock,
    ) -> bool:
        """Register both controllers."""
        try:
            settings = SettingsController(
                state_store=state_store,
                hydrator=hydrator,
                graph=graph,
                env_policy=env_policy,
                on_hydrated=on_hydrated,
                write_lock=write_lock,
            )
            profiles = ProfileController(
                UsageProfileService(state_store, settings.m_apply_built_document),
                lambda: SettingsApiWiring.s_DelayMs(graph, state_store),
            )
            return settings.m_register_routes(router) and profiles.m_register_routes(router)
        except Exception:
            return False
        finally:
            pass
