"""Atomic text write and copy notes for LocalJsonSettingsRepository."""

import json
import os
from pathlib import Path

from src.common import AtomicFileWriter
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.storage_constants import StorageConstants
from src.dsp_core import ServiceResult, StatusCode


def Config_Describe_Copy(kept: ServiceResult[str], made: str, failed: str) -> str:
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


def Config_Encode_Document(saved: dict[str, object]) -> ServiceResult[str]:
    """Return the text of the settings file, or an error when it could not be loaded again."""
    try:
        try:
            text = json.dumps(
                saved, indent=SettingsSchemaConstants.JSON_INDENT, allow_nan=False
            ) + StorageConstants.LINE_NEWLINE
        except (TypeError, ValueError) as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_SAVE_FAILED}: "
                f"{StorageConstants.MSG_NOT_READABLE_AGAIN} ({exc})",
                code=StatusCode.INVALID_PARAMETER,
            )
        size = len(text.encode(StorageConstants.UTF8_ENCODING))
        if size > StorageConstants.MAX_SETTINGS_FILE_BYTES:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_SAVE_FAILED}: "
                f"{StorageConstants.MSG_FILE_TOO_LARGE}: {size}",
                code=StatusCode.INVALID_PARAMETER,
            )
        return ServiceResult.s_Ok(text)
    except Exception:
        raise
    finally:
        pass


def Config_Join_Notes(*notes: str) -> str:
    """Return the sentences for the user as one text, without the empty ones."""
    try:
        return " ".join(note for note in notes if note)
    except Exception as exc:
        raise RuntimeError("Failed to join the notes for the user") from exc
    finally:
        pass


def Config_Write_Atomic_Text(target_path: Path, payload_text: str) -> bool:
    """Write text to a file of its own, which then replaces target_path in one step.

    A linked file stays linked: what the link points to is replaced.
    """
    try:
        payload = payload_text.encode(StorageConstants.UTF8_ENCODING)
        if target_path.is_symlink():
            target_path = Path(os.path.realpath(target_path))
        return AtomicFileWriter.s_Write(target_path, payload)
    except OSError:
        raise
    finally:
        pass

