"""Composition helper registering the settings, first-start profile and preset routes."""

import threading
from collections.abc import Callable

from src.api import ApiRouter, EqPresetController, ProfileController, SettingsController
from src.app.chain_delay_reporter import ChainDelayReporter
from src.config import (
    EqPresetLibraryService,
    PipelineStateStoreService,
    RuntimeEnvironmentPolicy,
    SettingsRuntimeHydrator,
    UsageProfileService,
)
from src.dsp_graph import AudioGraphService


class SettingsApiWiring:
    """Profiles go through the same checks as an imported settings file."""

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
        """Register the three controllers."""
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
                ChainDelayReporter(graph, state_store).m_get_delay_ms,
                write_lock,
            )
            presets = EqPresetController(EqPresetLibraryService(state_store), write_lock)
            controllers = (settings, profiles, presets)
            return all(controller.m_register_routes(router) for controller in controllers)
        except Exception:
            return False
        finally:
            pass
