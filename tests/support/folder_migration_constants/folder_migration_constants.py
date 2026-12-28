"""File names and payloads of the settings folder migration tests."""

from typing import ClassVar

from src.config import SettingsSchemaConstants
from src.config.storage_constants import StorageConstants


class FolderMigrationConstants:
    """The old folder's files, the copied-folder marker, and faked file modes."""

    SETTINGS: str = SettingsSchemaConstants.SETTINGS_FILENAME
    BACKUP: str = f"{SETTINGS}{SettingsSchemaConstants.BACKUP_SUFFIX}"
    MARKER: ClassVar[dict[str, bytes]] = {StorageConstants.FOLDER_COPIED_MARKER: b""}
    FILES: ClassVar[dict[str, bytes]] = {
        SETTINGS: b'{"a": 1}',
        BACKUP: b'{"a": 0}',
        "settings.v4.json": b"old",
        "settings.json.corrupt.20261223T193306Z": b"\xff",
    }
    SYMLINK_MODE: int = 0o120777
    REGULAR_FILE_MODE: int = 0o100644
