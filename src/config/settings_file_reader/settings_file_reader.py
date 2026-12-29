"""Reads, checks and upgrades one settings file."""

import json
import time
from pathlib import Path

from src.common import AtomicFileWriter, JsonNumber
from src.config.settings_document_reader import SettingsDocumentReader
from src.config.settings_file_content import SettingsFileContent
from src.config.settings_node_rules import SettingsNodeRules
from src.config.storage_constants import StorageConstants
from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import NodeIds, ServiceResult, StatusCode


class SettingsFileReader:
    """Turns a settings file into its content, or into the reason why it cannot be used."""

    @staticmethod
    def s_Read(file_path: Path) -> ServiceResult[SettingsFileContent]:
        """Read, size-check, JSON-decode, migrate, and validate a settings file.

        The code ERROR says that the file could not be read, so its content may be good; any
        other code that the content cannot be used.
        """
        try:
            try:
                file_size = file_path.stat().st_size
                if file_size > StorageConstants.MAX_SETTINGS_FILE_BYTES:
                    return ServiceResult.s_Err(
                        f"{StorageConstants.MSG_FILE_TOO_LARGE}: {file_size}",
                        code=StatusCode.INVALID_PARAMETER,
                    )
                raw_text = SettingsFileReader.s_ReadText(file_path)
            except OSError as exc:
                return LoggedFailure.s_Unexpected(
                    exc, RuntimeEventCategory.SETTINGS, StorageConstants.MSG_READ_ERR
                )

            try:
                decoded = JsonNumber.s_Decode(raw_text, StorageConstants.MSG_NON_FINITE_JSON)
            except (json.JSONDecodeError, ValueError, OverflowError, RecursionError) as exc:
                return LoggedFailure.s_Answer(
                    StorageConstants.MSG_INVALID_JSON,
                    exc,
                    RuntimeEventCategory.SETTINGS,
                    code=StatusCode.INVALID_PARAMETER,
                )

            reading = SettingsDocumentReader.s_Read(decoded)
            parsed = reading.m_get_data()
            if reading.m_is_err() or parsed is None:
                return ServiceResult.s_Err(
                    reading.m_get_message(), code=reading.m_get_code()
                )
            return ServiceResult.s_Ok(SettingsFileContent(parsed, raw_text))
        except UnicodeDecodeError as exc:
            return LoggedFailure.s_Answer(
                StorageConstants.MSG_INVALID_JSON,
                exc,
                RuntimeEventCategory.SETTINGS,
                code=StatusCode.INVALID_PARAMETER,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StorageConstants.MSG_READ_ERR
            )
        finally:
            pass

    @staticmethod
    def s_ReadText(file_path: Path) -> str:
        """Return the text of a file; a virus scanner or a backup may hold it for a moment."""
        try:
            for _ in range(1, AtomicFileWriter.REPLACE_ATTEMPTS):
                try:
                    return file_path.read_text(encoding=StorageConstants.READ_ENCODING)
                except PermissionError:
                    time.sleep(AtomicFileWriter.REPLACE_PAUSE_S)
            return file_path.read_text(encoding=StorageConstants.READ_ENCODING)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_IsEqUsable(document: UserSettingsDocument) -> bool:
        """Return False when the eq node would refuse the saved equalizer values."""
        try:
            equalizer = document.m_get_nodes().get(NodeIds.EQ)
            if equalizer is None:
                return True
            checked = SettingsNodeRules.s_CheckTogether(NodeIds.EQ, equalizer.m_get_params())
            return checked.m_is_ok()
        except Exception:
            return False
        finally:
            pass
