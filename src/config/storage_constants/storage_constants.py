"""OS environment keys, file encoding, retry policy, and storage diagnostic messages."""


class StorageConstants:
    """OS environment keys, file encoding, retry policy, and storage diagnostic messages."""

    ENV_LOCALAPPDATA: str = "LOCALAPPDATA"
    ENV_APPDATA: str = "APPDATA"
    ENV_XDG_CONFIG_HOME: str = "XDG_CONFIG_HOME"
    PLATFORM_WIN32: str = "win32"
    PLATFORM_DARWIN: str = "darwin"
    MACOS_DIR_LIBRARY: str = "Library"
    MACOS_DIR_APP_SUPPORT: str = "Application Support"
    LINUX_DIR_CONFIG: str = ".config"
    WIN_DIR_APPDATA: str = "AppData"
    WIN_DIR_LOCAL: str = "Local"
    UTF8_ENCODING: str = "utf-8"
    FILE_WRITE_MODE: str = "w"
    LINE_NEWLINE: str = "\n"
    QUARANTINE_TIME_FMT: str = "%Y%m%dT%H%M%SZ"
    VERSIONED_TIME_FMT: str = "%Y%m%dT%H%M%S%fZ"
    QUARANTINE_COUNTER_START: int = 1
    ATOMIC_REPLACE_RETRIES: int = 3
    ATOMIC_REPLACE_RETRY_SEC: float = 0.02
    MEMORY_LOCATION: str = "memory://ephemeral"

    MSG_DIR_CREATED: str = "Settings directory ready"
    MSG_DIR_CREATE_ERR: str = "Unable to create config directory"
    MSG_READ_ERR: str = "Failed reading settings file"
    MSG_LOADED_PRIMARY: str = "Settings loaded from primary local file"
    MSG_LOADED_BACKUP_AFTER_CORRUPT: str = "Primary settings corrupted; recovered from backup"
    MSG_LOADED_BACKUP_PRIMARY_MISSING: str = "Primary settings missing; recovered from backup"
    MSG_LOADED_DEFAULTS: str = "Initialized with factory default settings"
    MSG_LOADED_MEMORY: str = "Loaded settings from in-memory store"
    MSG_UPGRADED: str = (
        "Your settings were updated for this version. The old file is kept as {name}."
    )
    MSG_UPGRADED_NO_COPY: str = (
        "Your settings were updated for this version, but the old file could not be copied."
    )
    MSG_NEWER_OLD_USED: str = (
        "Your settings were saved by a newer version of the app and are kept as {name}. "
        "Your last settings from before that are used."
    )
    MSG_NEWER_DEFAULTS_USED: str = (
        "Your settings were saved by a newer version of the app and are kept as {name}. "
        "This version starts with the default settings."
    )
    MSG_SAVED_OK: str = "Settings saved atomically to local storage"
    MSG_DELETED_OK: str = "Settings files deleted"
    MSG_DELETE_ERR: str = "Failed deleting settings files"
    MSG_FILE_TOO_LARGE: str = "Settings file exceeds 2 MiB size limit"
    MSG_INVALID_JSON: str = "Settings file is not valid JSON"
    MSG_NON_FINITE_JSON: str = "Settings file contains unsupported NaN or Infinity token"
    MSG_SAVE_FAILED: str = "Failed to persist settings file"
    PREFIX_PRIMARY_REJECTED: str = "Primary settings rejected"
    PREFIX_QUARANTINED: str = "Quarantined corrupt file to"
    PREFIX_BACKUP_REJECTED: str = "Backup settings rejected"

