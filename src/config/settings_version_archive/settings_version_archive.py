"""Copies of the settings file that must not be lost.

Kept are files of another schema version, damaged files and files that somebody else changed;
corrupt files are renamed.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from src.common import AtomicFileWriter
from src.config.settings_file_reader import SettingsFileReader
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.storage_constants import StorageConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult


class SettingsVersionArchive:
    """Keeps settings.v<version>.json and copies with another mark next to the settings file.

    None is ever overwritten.
    """

    def __init__(self, settings_path: Path) -> None:
        """settings_path is the live settings file."""
        try:
            self.__m_path: Path = settings_path
        except Exception as exc:
            raise RuntimeError("Failed to initialize SettingsVersionArchive") from exc
        finally:
            pass

    @staticmethod
    def s_DescribeCopy(kept: ServiceResult[str], made: str, failed: str) -> str:
        """Return the sentence for the user about a copy of the settings file."""
        try:
            name = kept.m_get_data()
            if kept.m_is_err() or name is None:
                return failed
            return made.format(name=name)
        except Exception:
            return failed
        finally:
            pass

    def m_free_path(self, version: object) -> Path:
        """Return settings.v<version>.json, or a name with the time when that one is taken."""
        try:
            return self.__m_marked_path(f"{StorageConstants.VERSION_COPY_MARK[1:]}{version}")
        except Exception as exc:
            raise ValueError("Failed to name the settings copy") from exc
        finally:
            pass

    def __m_marked_path(self, mark: str) -> Path:
        """Return a free <stem>.<mark>.json, with the time when the plain name is taken."""
        try:
            named = f"{self.__m_path.stem}.{mark}"
            stamp = datetime.now(timezone.utc).strftime(StorageConstants.VERSIONED_TIME_FMT)
            return self.__m_unused_path(named, f"{named}-{stamp}", "-", self.__m_path.suffix)
        except Exception as exc:
            raise ValueError("Failed to name the settings copy") from exc
        finally:
            pass

    def __m_unused_path(self, first: str, then: str, separator: str, suffix: str) -> Path:
        """Return the first name that no file has: first, then, then with a number."""
        try:
            candidate = self.__m_path.with_name(f"{first}{suffix}")
            if candidate.exists():
                candidate = self.__m_path.with_name(f"{then}{suffix}")
            counter = StorageConstants.QUARANTINE_COUNTER_START
            while candidate.exists():
                candidate = self.__m_path.with_name(f"{then}{separator}{counter}{suffix}")
                counter += 1
            return candidate
        except Exception as exc:
            raise ValueError("Failed to find a free file name") from exc
        finally:
            pass

    def m_keep_before_upgrade(self, raw_text: str) -> ServiceResult[str]:
        """Copy the file as it was before the upgrade; data is the name of the copy.

        The rotating backup is upgraded too from the second save on; this copy is never touched.
        The same content is kept once, also when the upgrade runs at every start.
        """
        try:
            version = json.loads(raw_text).get(SettingsJsonKeys.SCHEMA_VERSION, 0)
            mark = f"{StorageConstants.VERSION_COPY_MARK.removeprefix('.')}{version}"
            return ServiceResult.s_Ok(self.__m_copy_once(raw_text, mark), "")
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass

    def m_keep_changed_outside(self, raw_text: str) -> ServiceResult[str]:
        """Copy a file that somebody else has written; data is the name of the copy."""
        try:
            name = self.__m_copy_once(raw_text, StorageConstants.CHANGED_OUTSIDE_MARK)
            return ServiceResult.s_Ok(name, "")
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass

    def m_keep_damaged_settings(self, raw_text: str) -> ServiceResult[str]:
        """Copy a file of which parts were refused; data is the name of the copy."""
        try:
            name = self.__m_copy_once(raw_text, StorageConstants.DAMAGED_SETTINGS_MARK)
            return ServiceResult.s_Ok(name, "")
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass

    def m_keep_refused_values(self, raw_text: str) -> ServiceResult[str]:
        """Copy a file with values or wires that the running app refused; data is the copy's name.

        A copy that was made for another damage of the same file is enough.
        """
        try:
            name = self.__m_find_copy(raw_text, StorageConstants.ANY_DAMAGED_MARK)
            if not name:
                name = self.__m_copy_once(raw_text, StorageConstants.DAMAGED_SETTINGS_MARK)
            return ServiceResult.s_Ok(name, "")
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass

    def m_keep_damaged_presets(self, raw_text: str) -> ServiceResult[str]:
        """Copy a file whose presets were refused; data is the name of the copy."""
        try:
            name = self.__m_copy_once(raw_text, StorageConstants.DAMAGED_PRESETS_MARK)
            return ServiceResult.s_Ok(name, "")
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass

    def m_keep_damaged_curve(self, raw_text: str) -> ServiceResult[str]:
        """Copy a file whose equalizer was refused; data is the name of the copy."""
        try:
            name = self.__m_copy_once(raw_text, StorageConstants.DAMAGED_CURVE_MARK)
            return ServiceResult.s_Ok(name, "")
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass

    def __m_find_copy(self, raw_text: str, marks: str) -> str:
        """Return the name of a copy with this content; marks is a file name pattern."""
        try:
            stem, suffix = self.__m_path.stem, self.__m_path.suffix
            payload = raw_text.encode(StorageConstants.UTF8_ENCODING)
            for copy in self.__m_path.parent.glob(f"{stem}.{marks}{suffix}"):
                if copy.is_file() and copy.read_bytes() == payload:
                    return copy.name
            return ""
        except Exception as exc:
            raise RuntimeError("Failed to look for a copy of the settings file") from exc
        finally:
            pass

    def __m_copy_once(self, raw_text: str, mark: str) -> str:
        """Copy the file before a save changes it; return the name of the copy.

        The same content is copied only once per mark.
        """
        try:
            existing = self.__m_find_copy(raw_text, f"{mark}*")
            if existing:
                return existing
            target = self.__m_marked_path(mark)
            AtomicFileWriter.s_Write(target, raw_text.encode(StorageConstants.UTF8_ENCODING))
            return target.name
        except Exception as exc:
            raise RuntimeError("Failed to copy the settings file") from exc
        finally:
            pass

    def m_read_newer_version(self) -> int:
        """Return the schema version of a file that a newer app wrote, 0 for any other.

        Raises OSError when the file cannot be read.
        """
        try:
            if self.__m_path.stat().st_size > StorageConstants.MAX_SETTINGS_FILE_BYTES:
                return 0
            raw = json.loads(SettingsFileReader.s_ReadText(self.__m_path))
            version = raw.get(SettingsJsonKeys.SCHEMA_VERSION) if isinstance(raw, dict) else None
            newest = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            return version if isinstance(version, int) and version > newest else 0
        except OSError:
            raise
        except Exception:
            return 0
        finally:
            pass

    def m_move_unusable(self, newer_version: int) -> ServiceResult[str]:
        """Rename the live file, of a newer app or (version 0) a corrupt one; data is its name."""
        try:
            if newer_version:
                return self.m_set_aside(newer_version)
            return self.m_quarantine_corrupt()
        except Exception:
            raise
        finally:
            pass

    def m_set_aside(self, version: int) -> ServiceResult[str]:
        """Rename the live file to its versioned name; data is that name, an error keeps it."""
        try:
            target = self.m_free_path(version)
            AtomicFileWriter.s_Replace(self.__m_path, target)
            return ServiceResult.s_Ok(target.name, "")
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StorageConstants.MSG_SET_ASIDE_FAILED
            )
        finally:
            pass

    def m_quarantine_corrupt(self) -> ServiceResult[str]:
        """Rename a corrupt live file to <name>.corrupt.<utc>; data is that name."""
        try:
            stamp = datetime.now(timezone.utc).strftime(StorageConstants.QUARANTINE_TIME_FMT)
            named = f"{self.__m_path.name}{StorageConstants.CORRUPT_SUFFIX_PREFIX}{stamp}"
            candidate = self.__m_unused_path(named, named, ".", "")
            AtomicFileWriter.s_Replace(self.__m_path, candidate)
            return ServiceResult.s_Ok(candidate.name, "")
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StorageConstants.MSG_QUARANTINE_FAILED
            )
        finally:
            pass

    def m_list_copies(self) -> list[Path]:
        """Return the copies from before upgrades, newest first."""
        try:
            stem, mark = self.__m_path.stem, StorageConstants.VERSION_COPY_MARK
            pattern = f"{stem}{mark}*{self.__m_path.suffix}"
            found = [item for item in self.__m_path.parent.glob(pattern) if item.is_file()]
            return sorted(found, key=lambda item: item.stat().st_mtime, reverse=True)
        except Exception:
            return []
        finally:
            pass
