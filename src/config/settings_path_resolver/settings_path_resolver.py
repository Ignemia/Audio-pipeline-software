"""Resolves OS-appropriate local user configuration paths with CLI & env overrides."""

import os
import sys
from pathlib import Path

from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.storage_constants import StorageConstants
from src.dsp_core import ServiceResult, StatusCode


class SettingsPathResolver:
    """Resolves OS-appropriate local user configuration paths with CLI & env overrides."""

    @staticmethod
    def s_ResolveConfigDir(override_dir: Path | None = None) -> Path:
        """Resolve config directory: override_dir > RESONANT_AUDIO_CONFIG_DIR > OS AppData."""
        try:
            if override_dir is not None:
                return override_dir.expanduser().resolve()

            env_dir = os.environ.get(SettingsSchemaConstants.ENV_CONFIG_DIR, "").strip()
            if env_dir:
                return Path(env_dir).expanduser().resolve()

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
                return (base_path / SettingsSchemaConstants.APP_DIR_NAME).resolve()

            if sys.platform == StorageConstants.PLATFORM_DARWIN:
                return (
                    Path.home()
                    / StorageConstants.MACOS_DIR_LIBRARY
                    / StorageConstants.MACOS_DIR_APP_SUPPORT
                    / SettingsSchemaConstants.APP_DIR_NAME
                ).resolve()

            xdg_str = os.environ.get(StorageConstants.ENV_XDG_CONFIG_HOME, "").strip()
            xdg_base = (
                Path(xdg_str).expanduser()
                if xdg_str
                else Path.home() / StorageConstants.LINUX_DIR_CONFIG
            )
            return (xdg_base / SettingsSchemaConstants.APP_DIR_NAME).resolve()
        except Exception as exc:
            raise RuntimeError("Failed to resolve configuration directory") from exc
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
