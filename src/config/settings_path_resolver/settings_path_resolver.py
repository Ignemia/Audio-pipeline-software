"""Resolves OS-appropriate local user configuration paths with CLI & env overrides."""

import os
import sys
from pathlib import Path

from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.storage_constants import StorageConstants
from src.dsp_core import ServiceResult, StatusCode


class SettingsPathResolver:
    """Resolves OS-appropriate local user configuration paths with CLI & env overrides.

    Windows keeps %LOCALAPPDATA%/SimplyVoice; Linux and macOS use ~/.SimplyVoice.
    """

    @staticmethod
    def s_ResolveConfigDir(override_dir: Path | None = None) -> Path:
        """Resolve config dir: override > SIMPLY_VOICE_CONFIG_DIR > RESONANT_AUDIO_CONFIG_DIR."""
        try:
            if override_dir is not None:
                return override_dir.expanduser().resolve()
            chosen = SettingsPathResolver.s_ResolveEnvironmentDir()
            if chosen is not None:
                return chosen
            name = SettingsSchemaConstants.APP_DIR_NAME
            if sys.platform == StorageConstants.PLATFORM_WIN32:
                return SettingsPathResolver.c_PlatformDir(name)
            return (Path.home() / f"{StorageConstants.HOME_DIR_PREFIX}{name}").resolve()
        except Exception as exc:
            raise RuntimeError("Failed to resolve configuration directory") from exc
        finally:
            pass

    @staticmethod
    def s_ResolveFormerConfigDirs() -> tuple[Path, ...]:
        """Return the folders earlier versions used, the newest first.

        Outside Windows that is the operating system's folder for the current name, then the one
        for the former name; on Windows only the former name's folder.
        """
        try:
            former = SettingsPathResolver.c_PlatformDir(
                SettingsSchemaConstants.FORMER_APP_DIR_NAME
            )
            if sys.platform == StorageConstants.PLATFORM_WIN32:
                return (former,)
            current = SettingsPathResolver.c_PlatformDir(SettingsSchemaConstants.APP_DIR_NAME)
            return (current, former)
        except Exception as exc:
            raise RuntimeError("Failed to resolve the former configuration directories") from exc
        finally:
            pass

    @staticmethod
    def s_ResolveEnvironmentDir() -> Path | None:
        """Return the folder an environment variable names; None when none is set."""
        try:
            for name in (
                SettingsSchemaConstants.ENV_CONFIG_DIR,
                SettingsSchemaConstants.FORMER_ENV_CONFIG_DIR,
            ):
                value = os.environ.get(name, "").strip()
                if value:
                    return Path(value).expanduser().resolve()
            return None
        except Exception as exc:
            raise RuntimeError("Failed to read the configuration directory variable") from exc
        finally:
            pass

    @staticmethod
    def c_PlatformDir(app_dir_name: str) -> Path:
        """Return the folder the operating system's own convention gives this application name."""
        try:
            if sys.platform == StorageConstants.PLATFORM_WIN32:
                base_str = (
                    os.environ.get(StorageConstants.ENV_LOCALAPPDATA, "").strip()
                    or os.environ.get(StorageConstants.ENV_APPDATA, "").strip()
                )
                base_path = (
                    Path(base_str)
                    if base_str
                    else Path.home()
                    / StorageConstants.WIN_DIR_APPDATA
                    / StorageConstants.WIN_DIR_LOCAL
                )
                return (base_path / app_dir_name).resolve()

            if sys.platform == StorageConstants.PLATFORM_DARWIN:
                return (
                    Path.home()
                    / StorageConstants.MACOS_DIR_LIBRARY
                    / StorageConstants.MACOS_DIR_APP_SUPPORT
                    / app_dir_name
                ).resolve()

            xdg_str = os.environ.get(StorageConstants.ENV_XDG_CONFIG_HOME, "").strip()
            xdg_base = (
                Path(xdg_str).expanduser()
                if xdg_str
                else Path.home() / StorageConstants.LINUX_DIR_CONFIG
            )
            return (xdg_base / app_dir_name).resolve()
        except Exception as exc:
            raise RuntimeError("Failed to resolve the application folder") from exc
        finally:
            pass

    @staticmethod
    def s_ResolveSettingsFile(override_dir: Path | None = None) -> Path:
        """Resolve full path to settings.json."""
        try:
            return (
                SettingsPathResolver.s_ResolveConfigDir(override_dir=override_dir)
                / SettingsSchemaConstants.SETTINGS_FILENAME
            )
        except Exception as exc:
            raise RuntimeError("Failed to resolve settings file path") from exc
        finally:
            pass

    @staticmethod
    def s_EnsureDirectoryExists(config_dir: Path) -> ServiceResult[Path]:
        """Create configuration directory tree if missing."""
        try:
            config_dir.mkdir(parents=True, exist_ok=True)
            return ServiceResult.s_Ok(config_dir, StorageConstants.MSG_DIR_CREATED)
        except OSError as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_DIR_CREATE_ERR} '{config_dir}': {exc}",
                code=StatusCode.ERROR,
            )
        finally:
            pass
