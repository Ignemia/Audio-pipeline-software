"""OS environment keys, folder and file names, encoding, and storage diagnostic messages."""

from src.dsp_core import DspBaseConstants


class StorageConstants:
    """OS environment keys, folder and file names, encoding, and storage diagnostic messages."""

    APP_DIR_NAME: str = "SimplyVoice"
    FORMER_APP_DIR_NAME: str = "ResonantAudio"  # settings of earlier versions are copied from here
    SETTINGS_FILENAME: str = "settings.json"
    BACKUP_SUFFIX: str = ".bak"
    BACKUP_FILENAME: str = f"{SETTINGS_FILENAME}{BACKUP_SUFFIX}"
    TEMP_SUFFIX: str = ".tmp"  # half-written files of earlier versions
    CORRUPT_SUFFIX_PREFIX: str = ".corrupt."
    ENV_CONFIG_DIR: str = "SIMPLY_VOICE_CONFIG_DIR"
    FORMER_ENV_CONFIG_DIR: str = "RESONANT_AUDIO_CONFIG_DIR"  # read when the new one is not set
    MAX_SETTINGS_FILE_MIB: int = 2
    MAX_SETTINGS_FILE_BYTES: int = MAX_SETTINGS_FILE_MIB * DspBaseConstants.BYTES_PER_MB
    ENV_LOCALAPPDATA: str = "LOCALAPPDATA"
    ENV_APPDATA: str = "APPDATA"
    ENV_XDG_CONFIG_HOME: str = "XDG_CONFIG_HOME"
    PLATFORM_DARWIN: str = "darwin"
    MACOS_DIR_LIBRARY: str = "Library"
    MACOS_DIR_APP_SUPPORT: str = "Application Support"
    LINUX_DIR_CONFIG: str = ".config"
    HOME_DIR_PREFIX: str = "."  # Linux and macOS: the settings folder is ~/.SimplyVoice
    WIN_DIR_APPDATA: str = "AppData"
    WIN_DIR_LOCAL: str = "Local"
    UTF8_ENCODING: str = "utf-8"
    # Skips the byte order mark that Notepad and Windows PowerShell put in front.
    READ_ENCODING: str = "utf-8-sig"
    LINE_NEWLINE: str = "\n"
    QUARANTINE_TIME_FMT: str = "%Y%m%dT%H%M%SZ"
    VERSIONED_TIME_FMT: str = "%Y%m%dT%H%M%S%fZ"
    QUARANTINE_COUNTER_START: int = 1
    VERSION_COPY_MARK: str = ".v"  # settings.v<version>.json
    MEMORY_LOCATION: str = "memory://ephemeral"

    FOLDER_COPIED_MARKER: str = "copied-from-former-name"
    MSG_FOLDER_COPIED: str = "Your settings were copied from {old} to {new}"
    MSG_FOLDER_MARK_FAILED: str = (
        "The folder {new} could not be marked as copied, so deleting the settings in it "
        "may bring the old ones back"
    )
    MSG_FOLDER_COPY_FAILED: str = (
        "Your settings could not be copied, so this run keeps using {old}"
    )
    MSG_FOLDER_CHECK_FAILED: str = "The settings folder {new} could not be checked"
    MSG_FOLDER_CLEANUP_FAILED: str = (
        "The half-copied files {files} could not be removed from {new}. Delete them before the "
        "next start, or it uses them instead of your settings"
    )
    MSG_FOLDER_FILE_TOO_LARGE: str = (
        "Settings folder file '{name}' exceeds "
        f"{MAX_SETTINGS_FILE_MIB} MiB size limit"
    )
    MSG_FOLDER_LEFT_BEHIND: str = (
        f"Files larger than {MAX_SETTINGS_FILE_MIB} MiB were left in the old folder: {{files}}"
    )
    MSG_FOLDER_ENTRY_EXISTS: str = "Unexpected entry already exists: {target}"
    MSG_READ_ERR: str = "The settings file could not be read"
    MSG_LOADED_PRIMARY: str = "Your settings were loaded"
    MSG_LOADED_BACKUP_AFTER_CORRUPT: str = (
        "Your settings file was damaged, so the settings from before the last change are used"
    )
    MSG_LOADED_BACKUP_PRIMARY_MISSING: str = "Your settings file was missing, so its backup is used"
    MSG_NEWER_SET_ASIDE: str = "Settings of a newer version were set aside"
    MSG_LOADED_DEFAULTS: str = "The app starts with the default settings"
    MSG_LOADED_MEMORY: str = "Loaded settings from in-memory store"
    MSG_UPGRADED: str = (
        "Your settings were updated for this version. The old file is kept as {name}."
    )
    MSG_UPGRADED_NO_COPY: str = (
        "Your settings were updated for this version, but the old file could not be copied."
    )
    CHANGED_OUTSIDE_MARK: str = "changed-outside"
    MSG_OUTSIDE_KEPT: str = (
        "The settings file held changes that this app had not read, for example of a second "
        "running copy. It is kept as {name}, and the settings of this app were saved."
    )
    MSG_OUTSIDE_NOT_KEPT: str = (
        "The settings file held changes that this app had not read, and it could not be copied. "
        "The settings of this app were saved."
    )
    DAMAGED_SETTINGS_MARK: str = "damaged-settings"
    MSG_SETTINGS_KEPT: str = (
        "Some settings could not be read and have their default values now. "
        "The file with them is kept as {name}."
    )
    MSG_SETTINGS_NOT_KEPT: str = (
        "Some settings could not be read and have their default values now, and the file with "
        "them could not be copied."
    )
    ANY_DAMAGED_MARK: str = "damaged-*"
    MSG_REFUSED_KEPT: str = (
        "Some settings could not be used and were removed or replaced. "
        "The file with them is kept as {name}."
    )
    MSG_REFUSED_NOT_KEPT: str = (
        "Some settings could not be used and were removed or replaced, and the file with them "
        "could not be copied."
    )
    DAMAGED_PRESETS_MARK: str = "damaged-presets"
    MSG_PRESETS_KEPT: str = (
        "Some equalizer presets could not be read. The file with them is kept as {name}."
    )
    MSG_PRESETS_NOT_KEPT: str = (
        "Some equalizer presets could not be read, and the file with them could not be copied."
    )
    DAMAGED_CURVE_MARK: str = "damaged-equalizer"
    MSG_CURVE_KEPT: str = (
        "Some saved equalizer settings could not be read. The file with them is kept as {name}."
    )
    MSG_CURVE_NOT_KEPT: str = (
        "Some saved equalizer settings could not be read, and the file with them could not be "
        "copied."
    )
    MSG_DAMAGED_BACKUP_USED: str = (
        "Your settings file was damaged and is kept as {name}. "
        "Your settings from before the last change are used."
    )
    MSG_DAMAGED_DEFAULTS_USED: str = (
        "Your settings file was damaged and is kept as {name}. "
        "The app starts with the default settings."
    )
    MSG_NEWER_OLD_USED: str = (
        "Your settings were saved by a newer version of the app and are kept as {name}. "
        "Your last settings from before that are used."
    )
    MSG_NEWER_DEFAULTS_USED: str = (
        "Your settings were saved by a newer version of the app and are kept as {name}. "
        "This version starts with the default settings."
    )
    MSG_SAVED_OK: str = "The settings were saved"
    MSG_FILE_TOO_LARGE: str = f"The settings file is larger than {MAX_SETTINGS_FILE_MIB} MiB"
    MSG_INVALID_JSON: str = "The settings file is damaged"
    MSG_NON_FINITE_JSON: str = "Settings file contains unsupported NaN or Infinity token"
    MSG_SET_ASIDE_FAILED: str = "The settings file of a newer version could not be renamed"
    MSG_QUARANTINE_FAILED: str = "The unreadable settings file could not be renamed"
    MSG_BACKUP_KEPT: str = "The backup of the settings could not be used and is kept as '{name}'"
    MSG_REPLACED_UNREADABLE: str = (
        "The settings file could not be read and is kept as {name}. "
        "The settings of the running app were saved."
    )
    MSG_SAVE_FAILED: str = "The settings file could not be written"
    MSG_SAVE_REFUSED: str = (
        f"{MSG_SAVE_FAILED}. Check that the disk is not full and that no other program uses it"
    )
    MSG_NOT_READABLE_AGAIN: str = "the settings contain a value that a settings file cannot hold"
    MSG_INCOMPLETE: str = "the settings are not complete"
    PREFIX_PRIMARY_REJECTED: str = "Your settings file could not be used"
    PREFIX_QUARANTINED: str = "The damaged file is kept as"
    PREFIX_BACKUP_REJECTED: str = "The backup of your settings could not be used"

