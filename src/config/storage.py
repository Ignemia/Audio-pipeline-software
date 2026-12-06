"""Local atomic JSON settings repository, OS path resolver, and backup crash recovery."""

import json
import os
import sys
import threading
import time
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path

from src.config.schema import (
    DefaultSettingsFactory,
    SettingsSchemaConstants,
    SettingsSchemaMigrator,
    UserSettingsDocument,
)
from src.dsp_core import ServiceResult, StatusCode


class StorageOrigin(Enum):
    """Source from which the active settings document was loaded."""

    DISK_PRIMARY = "disk_primary"
    DISK_BACKUP = "disk_backup"
    FACTORY_DEFAULTS = "factory_defaults"
    MEMORY = "memory"


class StorageJsonKeys:
    """Canonical dictionary keys for SettingsLoadOutcome serialization."""

    ORIGIN: str = "origin"
    SOURCE_PATH: str = "source_path"
    MIGRATED: str = "migrated"
    WARNINGS: str = "warnings"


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


class SettingsLoadOutcome:
    """Immutable descriptor returned by ISettingsRepository.load()."""

    def __init__(
        self,
        document: UserSettingsDocument,
        origin: StorageOrigin,
        source_path: Path | None = None,
        migrated: bool = False,
        warnings: tuple[str, ...] = (),
    ) -> None:
        self._document: UserSettingsDocument = document
        self._origin: StorageOrigin = origin
        self._source_path: Path | None = source_path
        self._migrated: bool = migrated
        self._warnings: tuple[str, ...] = warnings

    def get_document(self) -> UserSettingsDocument:
        """Return loaded UserSettingsDocument."""
        return self._document

    def get_origin(self) -> StorageOrigin:
        """Return StorageOrigin enum indicating how settings were obtained."""
        return self._origin

    def get_source_path(self) -> Path | None:
        """Return filesystem Path if loaded from disk, else None."""
        return self._source_path

    def was_migrated(self) -> bool:
        """Return True if an older schema version was upgraded during load."""
        return self._migrated

    def get_warnings(self) -> tuple[str, ...]:
        """Return non-fatal recovery or migration warning strings."""
        return self._warnings

    def to_dict(self) -> dict[str, object]:
        """Serialize load outcome metadata."""
        return {
            StorageJsonKeys.ORIGIN: self._origin.value,
            StorageJsonKeys.SOURCE_PATH: (
                str(self._source_path) if self._source_path is not None else None
            ),
            StorageJsonKeys.MIGRATED: self._migrated,
            StorageJsonKeys.WARNINGS: list(self._warnings),
        }


class SettingsPathResolver:
    """Resolves OS-appropriate local user configuration paths with CLI & env overrides."""

    @classmethod
    def resolve_config_dir(cls, override_dir: Path | None = None) -> Path:
        """Resolve config directory: override_dir > RESONANT_AUDIO_CONFIG_DIR > OS AppData."""
        if override_dir is not None:
            return override_dir.expanduser().resolve()

        env_dir = os.environ.get(SettingsSchemaConstants.ENV_CONFIG_DIR, "").strip()
        if env_dir:
            return Path(env_dir).expanduser().resolve()

        if sys.platform == StorageConstants.PLATFORM_WIN32:
            base_str = (
                os.environ.get(StorageConstants.ENV_LOCALAPPDATA, "").strip()
                or os.environ.get(StorageConstants.ENV_APPDATA, "").strip()
            )
            base_path = (
                Path(base_str)
                if base_str
                else Path.home() / StorageConstants.WIN_DIR_APPDATA / StorageConstants.WIN_DIR_LOCAL
            )
            return (base_path / SettingsSchemaConstants.APP_DIR_NAME).resolve()

        if sys.platform == StorageConstants.PLATFORM_DARWIN:
            return (
                Path.home()
                / StorageConstants.MACOS_DIR_LIBRARY
                / StorageConstants.MACOS_DIR_APP_SUPPORT
                / SettingsSchemaConstants.APP_DIR_NAME
            ).resolve()

        xdg_str = os.environ.get(StorageConstants.ENV_XDG_CONFIG_HOME, "").strip()
        xdg_base = (
            Path(xdg_str).expanduser()
            if xdg_str
            else Path.home() / StorageConstants.LINUX_DIR_CONFIG
        )
        return (xdg_base / SettingsSchemaConstants.APP_DIR_NAME).resolve()

    @classmethod
    def resolve_settings_file(cls, override_dir: Path | None = None) -> Path:
        """Resolve full path to settings.json."""
        return cls.resolve_config_dir(override_dir=override_dir) / (
            SettingsSchemaConstants.SETTINGS_FILENAME
        )

    @classmethod
    def ensure_directory_exists(cls, config_dir: Path) -> ServiceResult[Path]:
        """Create configuration directory tree if missing."""
        try:
            config_dir.mkdir(parents=True, exist_ok=True)
            return ServiceResult.s_Ok(config_dir, StorageConstants.MSG_DIR_CREATED)
        except OSError as exc:
            return ServiceResult.s_Err(
                f"{StorageConstants.MSG_DIR_CREATE_ERR} '{config_dir}': {exc}",
                code=StatusCode.ERROR,
            )


class ISettingsRepository(ABC):
    """Abstract repository contract decoupling state store from storage medium."""

    @abstractmethod
    def load(self) -> ServiceResult[SettingsLoadOutcome]:
        """Load settings document from storage, recovering or defaulting safely."""
        ...

    @abstractmethod
    def save(self, document: UserSettingsDocument) -> ServiceResult[Path | None]:
        """Persist settings document cleanly and atomically."""
        ...

    @abstractmethod
    def exists(self) -> bool:
        """Return True if a persisted settings payload currently exists."""
        ...

    @abstractmethod
    def delete(self) -> ServiceResult[bool]:
        """Delete persisted settings payload from storage."""
        ...

    @abstractmethod
    def get_location_descriptor(self) -> str:
        """Return human-readable storage path or URI."""
        ...


class LocalJsonSettingsRepository(ISettingsRepository):
    """Crash-safe local JSON repository using atomic .tmp + fsync + .bak rotation."""

    def __init__(
        self,
        settings_path: Path | None = None,
        config_dir: Path | None = None,
        migrator: SettingsSchemaMigrator | None = None,
        defaults: DefaultSettingsFactory | None = None,
    ) -> None:
        if settings_path is not None:
            resolved = settings_path.expanduser().resolve()
        else:
            resolved = SettingsPathResolver.resolve_settings_file(override_dir=config_dir)

        self._settings_path: Path = resolved
        self._backup_path: Path = Path(f"{resolved}{SettingsSchemaConstants.BACKUP_SUFFIX}")
        self._temp_path: Path = Path(f"{resolved}{SettingsSchemaConstants.TEMP_SUFFIX}")
        self._backup_temp_path: Path = Path(
            f"{self._backup_path}{SettingsSchemaConstants.TEMP_SUFFIX}"
        )
        self._migrator: SettingsSchemaMigrator = (
            migrator if migrator is not None else SettingsSchemaMigrator()
        )
        self._defaults: DefaultSettingsFactory = (
            defaults if defaults is not None else DefaultSettingsFactory()
        )
        self._io_lock: threading.RLock = threading.RLock()

    def get_settings_path(self) -> Path:
        """Return primary settings.json path."""
        return self._settings_path

    def get_backup_path(self) -> Path:
        """Return backup settings.json.bak path."""
        return self._backup_path

    def get_location_descriptor(self) -> str:
        """Return string representation of primary settings.json path."""
        return str(self._settings_path)

    def exists(self) -> bool:
        """Return True if primary settings.json exists on disk."""
        with self._io_lock:
            return self._settings_path.is_file()

    @classmethod
    def _reject_non_finite_constant(cls, raw_token: str) -> object:
        """Reject NaN/Infinity JSON tokens cleanly during file parsing."""
        raise ValueError(f"{StorageConstants.MSG_NON_FINITE_JSON}: {raw_token}")

    def _try_parse_file(
        self,
        file_path: Path,
    ) -> ServiceResult[tuple[UserSettingsDocument, bool, str]]:
        """Read, size-check, JSON-decode, migrate, and validate a settings file."""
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
            decoded = json.loads(
                raw_text,
                parse_constant=self._reject_non_finite_constant,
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

        migrated = self._migrator.needs_migration(decoded)
        mig_res = self._migrator.migrate(decoded)
        mig_data = mig_res.m_get_data()
        if mig_res.m_is_err() or mig_data is None:
            return ServiceResult.s_Err(mig_res.m_get_message(), code=mig_res.m_get_code())

        doc_res = UserSettingsDocument.from_dict(mig_data, strict=False)
        doc = doc_res.m_get_data()
        if doc_res.m_is_err() or doc is None:
            return ServiceResult.s_Err(doc_res.m_get_message(), code=doc_res.m_get_code())

        return ServiceResult.s_Ok((doc, migrated, raw_text))

    def _quarantine_corrupt_primary(self) -> str | None:
        """Rename corrupted primary settings.json to settings.json.corrupt.<utc>."""
        if not self._settings_path.exists():
            return None
        stamp = datetime.now(timezone.utc).strftime(StorageConstants.QUARANTINE_TIME_FMT)
        candidate = Path(
            f"{self._settings_path}{SettingsSchemaConstants.CORRUPT_SUFFIX_PREFIX}{stamp}"
        )
        counter = StorageConstants.QUARANTINE_COUNTER_START
        while candidate.exists():
            candidate = Path(
                f"{self._settings_path}{SettingsSchemaConstants.CORRUPT_SUFFIX_PREFIX}"
                f"{stamp}.{counter}"
            )
            counter += 1
        try:
            os.replace(self._settings_path, candidate)
            return str(candidate)
        except OSError:
            return None

    def _cleanup_temp_file(self, temp_path: Path) -> bool:
        """Best-effort removal of orphaned staging temp files after failed atomic writes."""
        try:
            if temp_path.exists():
                temp_path.unlink()
            return True
        except OSError:
            return False

    def _write_atomic_text(self, temp_path: Path, target_path: Path, payload_text: str) -> bool:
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
            self._cleanup_temp_file(temp_path)
            raise

    def load(self) -> ServiceResult[SettingsLoadOutcome]:
        """Load primary settings.json, quarantining corruption and recovering from .bak."""
        with self._io_lock:
            warnings: list[str] = []
            primary_was_corrupt = False

            if self._settings_path.is_file():
                primary_res = self._try_parse_file(self._settings_path)
                primary_data = primary_res.m_get_data()
                if primary_res.m_is_ok() and primary_data is not None:
                    doc, migrated, _raw = primary_data
                    return ServiceResult.s_Ok(
                        SettingsLoadOutcome(
                            document=doc,
                            origin=StorageOrigin.DISK_PRIMARY,
                            source_path=self._settings_path,
                            migrated=migrated,
                            warnings=(),
                        ),
                        StorageConstants.MSG_LOADED_PRIMARY,
                    )

                primary_was_corrupt = True
                warnings.append(
                    f"{StorageConstants.PREFIX_PRIMARY_REJECTED}: {primary_res.m_get_message()}"
                )
                quarantined = self._quarantine_corrupt_primary()
                if quarantined is not None:
                    warnings.append(f"{StorageConstants.PREFIX_QUARANTINED} '{quarantined}'")

            if self._backup_path.is_file():
                bak_res = self._try_parse_file(self._backup_path)
                bak_data = bak_res.m_get_data()
                if bak_res.m_is_ok() and bak_data is not None:
                    doc, migrated, _raw = bak_data
                    recovery_msg = (
                        StorageConstants.MSG_LOADED_BACKUP_AFTER_CORRUPT
                        if primary_was_corrupt
                        else StorageConstants.MSG_LOADED_BACKUP_PRIMARY_MISSING
                    )
                    warnings.append(recovery_msg)
                    return ServiceResult.s_Ok(
                        SettingsLoadOutcome(
                            document=doc,
                            origin=StorageOrigin.DISK_BACKUP,
                            source_path=self._backup_path,
                            migrated=migrated,
                            warnings=tuple(warnings),
                        ),
                        recovery_msg,
                    )
                warnings.append(
                    f"{StorageConstants.PREFIX_BACKUP_REJECTED}: {bak_res.m_get_message()}"
                )

            default_doc = self._defaults.create_default_document()
            return ServiceResult.s_Ok(
                SettingsLoadOutcome(
                    document=default_doc,
                    origin=StorageOrigin.FACTORY_DEFAULTS,
                    source_path=None,
                    migrated=False,
                    warnings=tuple(warnings),
                ),
                StorageConstants.MSG_LOADED_DEFAULTS,
            )

    def save(self, document: UserSettingsDocument) -> ServiceResult[Path | None]:
        """Atomically persist document to settings.json while rotating valid prior to .bak."""
        with self._io_lock:
            dir_res = SettingsPathResolver.ensure_directory_exists(self._settings_path.parent)
            if dir_res.m_is_err():
                return ServiceResult.s_Err(dir_res.m_get_message(), code=dir_res.m_get_code())

            serialized = (
                json.dumps(document.to_dict(), indent=SettingsSchemaConstants.JSON_INDENT)
                + StorageConstants.LINE_NEWLINE
            )

            try:
                if self._settings_path.is_file():
                    existing_res = self._try_parse_file(self._settings_path)
                    existing_data = existing_res.m_get_data()
                    if existing_res.m_is_ok() and existing_data is not None:
                        _doc, _migrated, existing_text = existing_data
                        self._write_atomic_text(
                            self._backup_temp_path,
                            self._backup_path,
                            existing_text,
                        )

                self._write_atomic_text(self._temp_path, self._settings_path, serialized)
                return ServiceResult.s_Ok(self._settings_path, StorageConstants.MSG_SAVED_OK)
            except OSError as exc:
                return ServiceResult.s_Err(
                    f"{StorageConstants.MSG_SAVE_FAILED}: {exc}",
                    code=StatusCode.ERROR,
                )

    def delete(self) -> ServiceResult[bool]:
        """Remove primary, backup, and temporary settings files from disk."""
        with self._io_lock:
            try:
                for target in (
                    self._settings_path,
                    self._backup_path,
                    self._temp_path,
                    self._backup_temp_path,
                ):
                    if target.exists():
                        target.unlink()
                return ServiceResult.s_Ok(True, StorageConstants.MSG_DELETED_OK)
            except OSError as exc:
                return ServiceResult.s_Err(
                    f"{StorageConstants.MSG_DELETE_ERR}: {exc}",
                    code=StatusCode.ERROR,
                    data=False,
                )


class InMemorySettingsRepository(ISettingsRepository):
    """Ephemeral thread-safe in-memory repository for unit tests and --no-persist runs."""

    def __init__(self, defaults: DefaultSettingsFactory | None = None) -> None:
        self._defaults: DefaultSettingsFactory = (
            defaults if defaults is not None else DefaultSettingsFactory()
        )
        self._document: UserSettingsDocument | None = None
        self._lock: threading.RLock = threading.RLock()

    def load(self) -> ServiceResult[SettingsLoadOutcome]:
        """Return saved in-memory clone or factory defaults."""
        with self._lock:
            if self._document is None:
                return ServiceResult.s_Ok(
                    SettingsLoadOutcome(
                        document=self._defaults.create_default_document(),
                        origin=StorageOrigin.FACTORY_DEFAULTS,
                        source_path=None,
                        migrated=False,
                        warnings=(),
                    ),
                    StorageConstants.MSG_LOADED_DEFAULTS,
                )
            return ServiceResult.s_Ok(
                SettingsLoadOutcome(
                    document=self._document.clone(),
                    origin=StorageOrigin.MEMORY,
                    source_path=None,
                    migrated=False,
                    warnings=(),
                ),
                StorageConstants.MSG_LOADED_MEMORY,
            )

    def save(self, document: UserSettingsDocument) -> ServiceResult[Path | None]:
        """Store a cloned snapshot in memory."""
        with self._lock:
            self._document = document.clone()
            return ServiceResult.s_Ok(None, StorageConstants.MSG_SAVED_OK)

    def exists(self) -> bool:
        """Return True if an in-memory settings snapshot has been saved."""
        with self._lock:
            return self._document is not None

    def delete(self) -> ServiceResult[bool]:
        """Clear saved in-memory snapshot."""
        with self._lock:
            self._document = None
            return ServiceResult.s_Ok(True, StorageConstants.MSG_DELETED_OK)

    def get_location_descriptor(self) -> str:
        """Return memory URI descriptor."""
        return StorageConstants.MEMORY_LOCATION


__all__ = [
    "StorageOrigin",
    "StorageJsonKeys",
    "StorageConstants",
    "SettingsLoadOutcome",
    "SettingsPathResolver",
    "ISettingsRepository",
    "LocalJsonSettingsRepository",
    "InMemorySettingsRepository",
]
