"""Where a run of the app keeps its recordings and settings."""

from pathlib import Path

from src.app.app_launch_options import AppLaunchOptions
from src.audio import RecorderConstants
from src.config import (
    EnvironmentConstants,
    InMemorySettingsRepository,
    ISettingsRepository,
    LocalJsonSettingsRepository,
    SettingsPathResolver,
)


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
            if config_dir is None and self.__m_options.m_is_test_env():
                config_dir = (
                    SettingsPathResolver.s_ResolveConfigDir()
                    / EnvironmentConstants.TEST_ENV_CONFIG_SUBDIR
                )
            return LocalJsonSettingsRepository(config_dir=config_dir)
        except Exception as exc:
            raise RuntimeError(f"No settings repository: {exc}") from exc
        finally:
            pass
