"""Reads, checks and upgrades one settings file."""

import json
from pathlib import Path

from src.config.settings_file_content import SettingsFileContent
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_schema_migrator import SettingsSchemaMigrator
from src.config.storage_constants import StorageConstants
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult, StatusCode


class SettingsFileReader:
    """Turns a settings file into its content, or into the reason why it cannot be used."""

    @staticmethod
    def s_Read(file_path: Path) -> ServiceResult[SettingsFileContent]:
        """Read, size-check, JSON-decode, migrate, and validate a settings file."""
        try:
            try:
                file_size = file_path.stat().st_size
                if file_size > StorageConstants.MAX_SETTINGS_FILE_BYTES:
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
                decoded = json.loads(
                    raw_text, parse_constant=SettingsFileReader.s_RejectNonFinite
                )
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

            migrated = SettingsSchemaMigrator.s_NeedsMigration(decoded)
            mig_res = SettingsSchemaMigrator.s_Migrate(decoded)
            mig_data = mig_res.m_get_data()
            if mig_res.m_is_err() or mig_data is None:
                return ServiceResult.s_Err(mig_res.m_get_message(), code=mig_res.m_get_code())

            doc_res = UserSettingsDocument.s_FromDict(mig_data, strict=False)
            doc = doc_res.m_get_data()
            if doc_res.m_is_err() or doc is None:
                return ServiceResult.s_Err(doc_res.m_get_message(), code=doc_res.m_get_code())

            return ServiceResult.s_Ok(SettingsFileContent(doc, migrated, raw_text))
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_READ_ERR} '{file_path}': {exc}",
                code=StatusCode.ERROR,
            )
        finally:
            pass

    @staticmethod
    def s_RejectNonFinite(raw_token: str) -> object:
        """Reject NaN/Infinity JSON tokens cleanly during file parsing."""
        try:
            raise ValueError(f"{StorageConstants.MSG_NON_FINITE_JSON}: {raw_token}")
        except Exception:
            raise
        finally:
            pass
