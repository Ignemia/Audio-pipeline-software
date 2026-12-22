"""Atomic I/O, JSON parsing, and quarantine helpers for LocalJsonSettingsRepository."""

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_schema_migrator import SettingsSchemaMigrator
from src.config.storage_constants import StorageConstants
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult, StatusCode


def Config_Reject_Non_Finite_Constant(raw_token: str) -> object:
    """Reject NaN/Infinity JSON tokens cleanly during file parsing."""
    try:
        raise ValueError(f"{StorageConstants.MSG_NON_FINITE_JSON}: {raw_token}")
    except Exception:
        raise
    finally:
        pass


def Config_Try_Parse_Settings_File(
    file_path: Path,
    migrator: SettingsSchemaMigrator,
) -> ServiceResult[tuple[UserSettingsDocument, bool, str]]:
    """Read, size-check, JSON-decode, migrate, and validate a settings file."""
    try:
        try:
            file_size = file_path.stat().st_size
            if file_size > SettingsSchemaConstants.MAX_SETTINGS_FILE_BYTES:
                return ServiceResult.s_Err(
                    f"{StorageConstants.MSG_FILE_TOO_LARGE}: {file_size}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            raw_text = file_path.read_text(encoding=StorageConstants.UTF8_ENCODING)
        except OSError as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_READ_ERR} '{file_path}': {exc}",
                code=StatusCode.ERROR,
            )

        try:
            decoded = json.loads(raw_text, parse_constant=Config_Reject_Non_Finite_Constant)
        except (json.JSONDecodeError, ValueError, OverflowError) as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_INVALID_JSON}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )

        if not isinstance(decoded, dict):
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_ROOT,
                code=StatusCode.INVALID_PARAMETER,
            )

        migrated = migrator.s_NeedsMigration(decoded)
        mig_res = migrator.s_Migrate(decoded)
        mig_data = mig_res.m_get_data()
        if mig_res.m_is_err() or mig_data is None:
            return ServiceResult.s_Err(mig_res.m_get_message(), code=mig_res.m_get_code())

        doc_res = UserSettingsDocument.s_FromDict(mig_data, strict=False)
        doc = doc_res.m_get_data()
        if doc_res.m_is_err() or doc is None:
            return ServiceResult.s_Err(doc_res.m_get_message(), code=doc_res.m_get_code())

        return ServiceResult.s_Ok((doc, migrated, raw_text))
    except Exception as exc:
        return ServiceResult.s_Err(
            f"{StorageConstants.MSG_READ_ERR} '{file_path}': {exc}",
            code=StatusCode.ERROR,
        )
    finally:
        pass


def Config_Quarantine_Corrupt_Primary(settings_path: Path) -> str | None:
    """Rename corrupted primary settings.json to settings.json.corrupt.<utc>."""
    try:
        if not settings_path.exists():
            return None
        stamp = datetime.now(timezone.utc).strftime(StorageConstants.QUARANTINE_TIME_FMT)
        candidate = Path(f"{settings_path}{SettingsSchemaConstants.CORRUPT_SUFFIX_PREFIX}{stamp}")
        counter = StorageConstants.QUARANTINE_COUNTER_START
        while candidate.exists():
            candidate = Path(
                f"{settings_path}{SettingsSchemaConstants.CORRUPT_SUFFIX_PREFIX}{stamp}.{counter}"
            )
            counter += 1
        os.replace(settings_path, candidate)
        return str(candidate)
    except OSError:
        return None
    finally:
        pass


def Config_Free_Versioned_Path(settings_path: Path, version: object) -> Path:
    """Return settings.v<version>.json, or a name with the time when that one is taken."""
    try:
        plain = settings_path.with_name(f"{settings_path.stem}.v{version}{settings_path.suffix}")
        if not plain.exists():
            return plain
        stamp = datetime.now(timezone.utc).strftime(StorageConstants.VERSIONED_TIME_FMT)
        return settings_path.with_name(
            f"{settings_path.stem}.v{version}-{stamp}{settings_path.suffix}"
        )
    except Exception as exc:
        raise ValueError("Failed to name the settings copy") from exc
    finally:
        pass


def Config_Keep_Before_Upgrade(settings_path: Path, raw_text: str) -> str:
    """Copy the file as it was before the upgrade and return what to tell the user.

    The rotating backup is upgraded too from the second save on; this copy is never touched.
    """
    try:
        version = json.loads(raw_text).get(SettingsJsonKeys.SCHEMA_VERSION, 0)
        target = Config_Free_Versioned_Path(settings_path, version)
        temp = Path(f"{target}{SettingsSchemaConstants.TEMP_SUFFIX}")
        Config_Write_Atomic_Text(temp, target, raw_text)
        return StorageConstants.MSG_UPGRADED.format(name=target.name)
    except Exception:
        return StorageConstants.MSG_UPGRADED_NO_COPY
    finally:
        pass


def Config_Set_Newer_Aside(settings_path: Path) -> str:
    """Rename a file that a newer app version wrote; return its new name, "" for any other."""
    try:
        if settings_path.stat().st_size > SettingsSchemaConstants.MAX_SETTINGS_FILE_BYTES:
            return ""
        raw = json.loads(settings_path.read_text(encoding=StorageConstants.UTF8_ENCODING))
        version = raw.get(SettingsJsonKeys.SCHEMA_VERSION) if isinstance(raw, dict) else None
        newest = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        if not isinstance(version, int) or version <= newest:
            return ""
        target = Config_Free_Versioned_Path(settings_path, version)
        os.replace(settings_path, target)
        return target.name
    except Exception:
        return ""
    finally:
        pass


def Config_List_Kept_Copies(settings_path: Path) -> list[Path]:
    """Return the copies from before upgrades, newest first."""
    try:
        pattern = f"{settings_path.stem}.v*{settings_path.suffix}"
        found = [item for item in settings_path.parent.glob(pattern) if item.is_file()]
        return sorted(found, key=lambda item: item.stat().st_mtime, reverse=True)
    except Exception:
        return []
    finally:
        pass


def Config_Cleanup_Temp_File(temp_path: Path) -> bool:
    """Best-effort removal of orphaned staging temp files after failed atomic writes."""
    try:
        if temp_path.exists():
            temp_path.unlink()
        return True
    except OSError:
        return False
    finally:
        pass


def Config_Write_Atomic_Text(temp_path: Path, target_path: Path, payload_text: str) -> bool:
    """Write text to temp_path, fsync, and atomically replace target_path with retries."""
    try:
        with open(
            temp_path,
            StorageConstants.FILE_WRITE_MODE,
            encoding=StorageConstants.UTF8_ENCODING,
            newline=StorageConstants.LINE_NEWLINE,
        ) as fh:
            fh.write(payload_text)
            fh.flush()
            os.fsync(fh.fileno())

        last_perm_err: PermissionError | None = None
        for attempt in range(StorageConstants.ATOMIC_REPLACE_RETRIES):
            try:
                os.replace(temp_path, target_path)
                return True
            except PermissionError as exc:
                last_perm_err = exc
                if attempt + 1 < StorageConstants.ATOMIC_REPLACE_RETRIES:
                    time.sleep(StorageConstants.ATOMIC_REPLACE_RETRY_SEC)
        if last_perm_err is not None:
            raise last_perm_err
        return True
    except OSError:
        Config_Cleanup_Temp_File(temp_path)
        raise
    finally:
        pass

