"""Where a run of the app keeps its recordings and settings."""

from pathlib import Path

from src import AppMetadata
from src.app.app_launch_options import AppLaunchOptions
from src.audio import RecorderConstants
from src.config import (
    EnvironmentConstants,
    FolderMoveOutcome,
    InMemorySettingsRepository,
    ISettingsRepository,
    LocalJsonSettingsRepository,
    SettingsFolderMigrator,
    SettingsPathResolver,
)
from src.diagnostics import RuntimeLog
from src.dsp_core import StatusCode


class LaunchStorageFactory:
    """--test-env keeps both apart from the real ones; --no-persist keeps settings in memory."""

    def __init__(self, options: AppLaunchOptions, repo_root: Path) -> None:
        """repo_root holds the recordings folder."""
        try:
            self.__m_options: AppLaunchOptions = options
            self.__m_repo_root: Path = repo_root
        except Exception as exc:
            raise RuntimeError("Failed to initialize LaunchStorageFactory") from exc
        finally:
            pass

    def m_get_recordings_dir(self) -> Path:
        """Return the folder new recordings go to."""
        try:
            folder = self.__m_repo_root / RecorderConstants.RECORDINGS_REL_DIR
            if self.__m_options.m_is_test_env():
                folder /= EnvironmentConstants.TEST_ENV_RECORDINGS_SUBDIR
            return folder
        except Exception as exc:
            raise RuntimeError(f"No recordings folder: {exc}") from exc
        finally:
            pass

    def m_create_settings_repository(self) -> ISettingsRepository:
        """Return the repository the settings are loaded from and saved to."""
        try:
            if self.__m_options.m_is_no_persist():
                return InMemorySettingsRepository()
            config_dir = self.__m_options.m_get_config_dir()
            if config_dir is None:
                config_dir = self.__m_prepare_config_dir()
            return LocalJsonSettingsRepository(config_dir=config_dir)
        except Exception as exc:
            raise RuntimeError(f"No settings repository: {exc}") from exc
        finally:
            pass

    def __m_prepare_config_dir(self) -> Path:
        """Copy an earlier version's folder into an empty one; return the folder to use."""
        try:
            current = self.__m_scoped(SettingsPathResolver.s_ResolveConfigDir())
            if SettingsPathResolver.s_ResolveEnvironmentDir() is not None:
                return current
            former = SettingsFolderMigrator.s_ChooseSource(
                tuple(
                    self.__m_scoped(folder)
                    for folder in SettingsPathResolver.s_ResolveFormerConfigDirs()
                )
            )
            moved = SettingsFolderMigrator.s_Migrate(former, current)
            if moved.m_get_message():
                print(f"[{AppMetadata.NAME}] {moved.m_get_message()}")
                if moved.m_is_err():  # the server may run hidden, where nobody reads the console
                    RuntimeLog.s_Error(moved.m_get_message())
                elif moved.m_get_code() == StatusCode.WARNING:  # not marked as copied
                    RuntimeLog.s_Warning(moved.m_get_message())
                else:
                    RuntimeLog.s_Info(moved.m_get_message())
            stays = moved.m_get_data() is FolderMoveOutcome.OLD_FOLDER_STAYS
            return former if stays else current
        except Exception as exc:
            raise RuntimeError(f"No settings folder: {exc}") from exc
        finally:
            pass

    def __m_scoped(self, folder: Path) -> Path:
        """Return the subfolder of the test environment, or the folder itself."""
        try:
            if self.__m_options.m_is_test_env():
                return folder / EnvironmentConstants.TEST_ENV_CONFIG_SUBDIR
            return folder
        except Exception as exc:
            raise RuntimeError("Failed to choose the settings folder") from exc
        finally:
            pass
