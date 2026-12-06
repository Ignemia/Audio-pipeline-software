"""ResonantAudio centralized pipeline state store and local settings persistence package."""

from src import AppMetadata, PackageInfoBase, PackageStatus
from src.config.schema import (
    DefaultSettingsFactory,
    GlobalSettingsModel,
    HardwareTier,
    NodePosition2D,
    NodeSettingsModel,
    OverarchingPresetId,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    SettingsSchemaMigrator,
    UiWindowSettings,
    UserSettingsDocument,
)
from src.config.state_store import (
    PipelineStateStoreService,
    SettingsRuntimeHydrator,
    SettingsSyncStatus,
)
from src.config.storage import (
    InMemorySettingsRepository,
    ISettingsRepository,
    LocalJsonSettingsRepository,
    SettingsLoadOutcome,
    SettingsPathResolver,
    StorageOrigin,
)


class ConfigPackageInfo(PackageInfoBase):
    """Identity descriptor for the configuration and state store package."""

    PACKAGE_NAME: str = "src.config"

    def m_get_package_name(self) -> str:
        """Return the fully qualified package name."""
        return self.PACKAGE_NAME

    def m_get_version(self) -> str:
        """Return the package version."""
        return AppMetadata.VERSION

    def m_get_status(self) -> PackageStatus:
        """Return the package lifecycle status."""
        return PackageStatus.READY


__all__ = [
    "ConfigPackageInfo",
    "HardwareTier",
    "OverarchingPresetId",
    "SettingsSchemaConstants",
    "SettingsJsonKeys",
    "NodePosition2D",
    "UiWindowSettings",
    "GlobalSettingsModel",
    "NodeSettingsModel",
    "UserSettingsDocument",
    "DefaultSettingsFactory",
    "SettingsSchemaMigrator",
    "StorageOrigin",
    "SettingsLoadOutcome",
    "SettingsPathResolver",
    "ISettingsRepository",
    "LocalJsonSettingsRepository",
    "InMemorySettingsRepository",
    "SettingsSyncStatus",
    "PipelineStateStoreService",
    "SettingsRuntimeHydrator",
]
