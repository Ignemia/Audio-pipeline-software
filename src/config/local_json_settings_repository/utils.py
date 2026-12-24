"""Atomic I/O, JSON parsing, and quarantine helpers for LocalJsonSettingsRepository."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from src.common import AtomicFileWriter
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_schema_migrator import SettingsSchemaMigrator
from src.config.storage_constants import StorageConstants
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import NodeIds, ServiceResult, StatusCode
from src.dsp_nodes.eq import EqParameterConfig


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


def Config_Is_Eq_Usable(document: UserSettingsDocument) -> bool:
    """Return False when the eq node would refuse the saved equalizer values."""
    try:
        equalizer = document.m_get_nodes().get(NodeIds.EQ)
        if equalizer is None:
            return True
        return EqParameterConfig().m_check_consistency(equalizer.m_get_params()).m_is_ok()
    except Exception:
        return False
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


def Config_Write_Atomic_Text(temp_path: Path, target_path: Path, payload_text: str) -> bool:
    """Write text to temp_path, which then replaces target_path in one step."""
    try:
        payload = payload_text.encode(StorageConstants.UTF8_ENCODING)
        return AtomicFileWriter.s_Write(target_path, payload, temp_path)
    except OSError:
        raise
    finally:
        pass

