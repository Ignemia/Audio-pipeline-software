"""Composition helper registering the settings, first-start profile and preset routes."""

import threading
from collections.abc import Callable

from src.api import ApiRouter, EqPresetController, ProfileController, SettingsController
from src.app.launcher_constants import LauncherConstants
from src.config import (
    EqPresetLibraryService,
    PipelineStateStoreService,
    RuntimeEnvironmentPolicy,
    SettingsApplyService,
    SettingsRuntimeHydrator,
    UsageProfileService,
)
from src.diagnostics import RuntimeLog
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
        """Register the settings, profile and EQ preset controllers."""
        try:
            apply_service = SettingsApplyService(
                state_store=state_store,
                hydrator=hydrator,
                graph=graph,
                env_policy=env_policy,
                on_hydrated=on_hydrated,
                write_lock=write_lock,
            )
            settings = SettingsController(state_store, apply_service, state_store.m_flush_now)
            profiles = ProfileController(
                UsageProfileService(state_store, apply_service.m_apply_built_document),
                write_lock,
            )
            presets = EqPresetController(EqPresetLibraryService(state_store), write_lock)
            controllers = (settings, profiles, presets)
            return all(controller.m_register_routes(router) for controller in controllers)
        except Exception as exc:
            RuntimeLog.s_Error(LauncherConstants.MSG_API_ROUTES_ERR, exc=exc)
            return False
        finally:
            pass
