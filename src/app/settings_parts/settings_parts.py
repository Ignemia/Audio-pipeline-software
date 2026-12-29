"""The saved settings and what puts them into the running parts."""

from src.app.launch_storage_factory import LaunchStorageFactory
from src.app.sound_parts import SoundParts
from src.config import (
    DefaultDocumentSource,
    ISettingsRepository,
    PipelineStateStoreService,
    RuntimeEnvironmentPolicy,
    SettingsRuntimeHydrator,
)


class SettingsParts:
    """Builds repository, store and hydrator; the settings are not read yet."""

    def __init__(
        self,
        storage: LaunchStorageFactory,
        env_policy: RuntimeEnvironmentPolicy,
        sound: SoundParts,
    ) -> None:
        """storage says where this run keeps its settings."""
        try:
            defaults = DefaultDocumentSource(env_policy, sound.m_graph)
            self.m_repository: ISettingsRepository = storage.m_create_settings_repository(defaults)
            self.m_state_store: PipelineStateStoreService = PipelineStateStoreService(
                repository=self.m_repository, defaults=defaults
            )
            self.m_hydrator: SettingsRuntimeHydrator = SettingsRuntimeHydrator(
                discovery=sound.m_discovery,
                graph=sound.m_graph,
                pipeline=sound.m_pipeline,
                engine=sound.m_engine,
                env_policy=env_policy,
            )
        except Exception as exc:
            raise RuntimeError(f"No settings services: {exc}") from exc
        finally:
            pass
