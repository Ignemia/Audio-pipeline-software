"""Copies of the settings file that belong to another schema version."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from src.common import AtomicFileWriter
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.storage_constants import StorageConstants


class SettingsVersionArchive:
    """Keeps settings.v<version>.json next to the settings file; none is ever overwritten."""

    def __init__(self, settings_path: Path) -> None:
        """settings_path is the live settings file."""
        try:
            self.__m_path: Path = settings_path
        except Exception as exc:
            raise RuntimeError("Failed to initialize SettingsVersionArchive") from exc
        finally:
            pass

    def m_free_path(self, version: object) -> Path:
        """Return settings.v<version>.json, or a name with the time when that one is taken."""
        try:
            stem, suffix = self.__m_path.stem, self.__m_path.suffix
            plain = self.__m_path.with_name(f"{stem}.v{version}{suffix}")
            if not plain.exists():
                return plain
            stamp = datetime.now(timezone.utc).strftime(StorageConstants.VERSIONED_TIME_FMT)
            return self.__m_path.with_name(f"{stem}.v{version}-{stamp}{suffix}")
        except Exception as exc:
            raise ValueError("Failed to name the settings copy") from exc
        finally:
            pass

    def m_keep_before_upgrade(self, raw_text: str) -> str:
        """Copy the file as it was before the upgrade and return what to tell the user.

        The rotating backup is upgraded too from the second save on; this copy is never touched.
        """
        try:
            version = json.loads(raw_text).get(SettingsJsonKeys.SCHEMA_VERSION, 0)
            target = self.m_free_path(version)
            temp = Path(f"{target}{SettingsSchemaConstants.TEMP_SUFFIX}")
            payload = raw_text.encode(StorageConstants.UTF8_ENCODING)
            AtomicFileWriter.s_Write(target, payload, temp)
            return StorageConstants.MSG_UPGRADED.format(name=target.name)
        except Exception:
            return StorageConstants.MSG_UPGRADED_NO_COPY
        finally:
            pass

    def m_set_newer_aside(self) -> str:
        """Rename a file that a newer app version wrote; return its new name, "" for any other."""
        try:
            if self.__m_path.stat().st_size > SettingsSchemaConstants.MAX_SETTINGS_FILE_BYTES:
                return ""
            raw = json.loads(self.__m_path.read_text(encoding=StorageConstants.UTF8_ENCODING))
            version = raw.get(SettingsJsonKeys.SCHEMA_VERSION) if isinstance(raw, dict) else None
            newest = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            if not isinstance(version, int) or version <= newest:
                return ""
            target = self.m_free_path(version)
            os.replace(self.__m_path, target)
            return target.name
        except Exception:
            return ""
        finally:
            pass

    def m_list_copies(self) -> list[Path]:
        """Return the copies from before upgrades, newest first."""
        try:
            pattern = f"{self.__m_path.stem}.v*{self.__m_path.suffix}"
            found = [item for item in self.__m_path.parent.glob(pattern) if item.is_file()]
            return sorted(found, key=lambda item: item.stat().st_mtime, reverse=True)
        except Exception:
            return []
        finally:
            pass
