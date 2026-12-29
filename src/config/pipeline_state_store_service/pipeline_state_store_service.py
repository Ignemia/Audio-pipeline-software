"""Thread-safe workstation state store with debounced layout persistence."""

import threading
from collections.abc import Callable
from contextlib import AbstractContextManager

from src.common import UtcClock
from src.config.debounced_flush_timer import DebouncedFlushTimer
from src.config.default_document_source import DefaultDocumentSource
from src.config.enums import SettingsSaving, StorageOrigin
from src.config.i_settings_document_store import ISettingsDocumentStore
from src.config.i_settings_repository import ISettingsRepository
from src.config.settings_load_outcome import SettingsLoadOutcome
from src.config.settings_sync_status import SettingsSyncStatus
from src.config.state_store_constants import StateStoreConstants
from src.config.storage_constants import StorageConstants
from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import LoggedFailure, RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult, StatusCode


class PipelineStateStoreService(ISettingsDocumentStore):
    """Thread-safe workstation state store with debounced layout persistence (zero RT locks)."""

    def __init__(
        self,
        repository: ISettingsRepository,
        debounce_sec: float = StateStoreConstants.AUTOSAVE_DEBOUNCE_SEC,
        defaults: DefaultDocumentSource | None = None,
    ) -> None:
        """defaults is the one that repository uses too."""
        try:
            self.__m_repository: ISettingsRepository = repository
            self.__m_defaults: DefaultDocumentSource = defaults or DefaultDocumentSource()
            self.__m_changes: threading.RLock = threading.RLock()  # always before __m_lock
            self.__m_lock: threading.RLock = threading.RLock()
            self.__m_document: UserSettingsDocument = self.__m_defaults.m_create()
            self.__m_origin: StorageOrigin = StorageOrigin.FACTORY_DEFAULTS
            self.__m_warnings: list[str] = []
            self.__m_notice: str = ""
            self.__m_notice_after_save: str = ""
            self.__m_retry_sec: float = StateStoreConstants.AUTOSAVE_RETRY_SEC
            self.__m_is_load_failed: bool = False  # the user's file holds more than this document
            self.__m_dirty: bool = False
            self.__m_revision: int = 0
            self.__m_save_count: int = 0
            self.__m_last_saved_iso: str = self.__m_document.m_get_saved_at_iso()
            self.__m_timer: DebouncedFlushTimer = DebouncedFlushTimer(
                debounce_sec, self.m_on_debounce_timer
            )
        except Exception as exc:
            raise ValueError("Failed to initialize PipelineStateStoreService") from exc
        finally:
            pass

    def m_initialize(self) -> ServiceResult[SettingsLoadOutcome]:
        """Load persisted settings, healing primary disk file on migration or .bak recovery.

        After a failed load nothing is saved: it would replace the settings that were not read.
        """
        try:
            with self.__m_lock:
                self.__m_timer.m_open()
                self.__m_is_load_failed = True
                self.__m_notice = StateStoreConstants.MSG_NOTHING_SAVED
                load_res = self.__m_repository.m_load()
                outcome = load_res.m_get_data()
                if load_res.m_is_err() or outcome is None:
                    RuntimeLog.s_Error(load_res.m_get_message(), RuntimeEventCategory.SETTINGS)
                    return load_res.m_as_error()

                self.__m_document = self.__m_defaults.m_drop_locked_nodes(
                    outcome.m_get_document()
                )
                self.__m_origin = outcome.m_get_origin()
                dropped = self.__m_document.m_get_eq_presets().m_get_problems()
                self.__m_warnings = [*outcome.m_get_warnings(), *dropped]
                for warning in self.__m_warnings:
                    RuntimeLog.s_Warning(warning, RuntimeEventCategory.SETTINGS)
                self.__m_notice = outcome.m_get_notice()
                self.__m_last_saved_iso = self.__m_document.m_get_saved_at_iso()
                self.__m_notice_after_save = outcome.m_get_notice_after_save()
                self.__m_is_load_failed = False

                stale = outcome.m_was_migrated() or self.__m_origin == StorageOrigin.DISK_BACKUP
                self.__m_dirty = stale
                if stale:
                    self.__m_save_automatically_locked()

                return ServiceResult.s_Ok(outcome, StateStoreConstants.MSG_INITIALIZED)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_LOAD_FAILED
            )
        finally:
            pass

    def m_add_warning(self, message: str) -> bool:
        """Append a non-fatal startup warning if not already recorded."""
        try:
            with self.__m_lock:
                if message and message not in self.__m_warnings:
                    self.__m_warnings.append(message)
                return True
        except Exception:
            return False
        finally:
            pass

    def m_drop_warnings(self, beginnings: tuple[str, ...]) -> bool:
        """Remove the warnings that begin like this: they are no longer true."""
        try:
            with self.__m_lock:
                self.__m_warnings = [
                    text for text in self.__m_warnings if not text.startswith(beginnings)
                ]
                return True
        except Exception:
            return False
        finally:
            pass

    def m_keep_before_repair(self) -> str:
        """Keep a copy of the saved settings before a repair; return the note for the user."""
        try:
            with self.__m_lock:
                return self.__m_repository.m_keep_before_repair()
        except Exception:
            return StorageConstants.MSG_REFUSED_NOT_KEPT
        finally:
            pass

    def __m_add_notice_locked(self, text: str) -> bool:
        """Tell the user something more; what is already said is not repeated."""
        try:
            if text and text not in self.__m_notice:
                self.__m_notice = f"{self.__m_notice} {text}".strip()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_hold_changes(self) -> AbstractContextManager[object]:
        """Return the lock that m_update_document takes too; reading goes on meanwhile."""
        try:
            return self.__m_changes
        except Exception as exc:
            raise RuntimeError("Failed to hold the settings changes") from exc
        finally:
            pass

    def m_get_document_snapshot(self) -> UserSettingsDocument:
        """Return the active UserSettingsDocument; it cannot be changed."""
        try:
            with self.__m_lock:
                return self.__m_document
        except Exception as exc:
            raise RuntimeError("Failed to read the settings document") from exc
        finally:
            pass

    def m_get_state_dict(self) -> dict[str, object]:
        """Return serialized settings dictionary."""
        try:
            with self.__m_lock:
                return self.__m_document.m_to_dict()
        except Exception as exc:
            raise RuntimeError("Failed to serialize the settings") from exc
        finally:
            pass

    def m_get_sync_status(self) -> SettingsSyncStatus:
        """Return current persistence status and counters."""
        try:
            with self.__m_lock:
                return SettingsSyncStatus(
                    storage_location=self.__m_repository.m_get_location_descriptor(),
                    origin=self.__m_origin,
                    dirty=self.__m_dirty,
                    last_saved_iso=self.__m_last_saved_iso,
                    revision=self.__m_revision,
                    save_count=self.__m_save_count,
                    warnings=tuple(self.__m_warnings),
                    notice=self.__m_notice,
                )
        except Exception as exc:
            raise RuntimeError("Failed to read sync status") from exc
        finally:
            pass

    def __m_schedule_debounced_flush_locked(self) -> bool:
        """Mark dirty and (re)start the debounce wait while holding __m_lock."""
        try:
            self.__m_dirty = True
            return self.__m_timer.m_schedule() or self.__m_save_automatically_locked()
        except Exception:
            return False
        finally:
            pass

    def m_on_debounce_timer(self, expected_gen: int) -> bool:
        """Flush pending changes only if generation matches and store is not shut down."""
        try:
            with self.__m_lock:
                if not self.__m_timer.m_is_current(expected_gen) or not self.__m_dirty:
                    return False
                return self.__m_save_automatically_locked()
        except Exception:
            return False
        finally:
            pass

    def __m_save_automatically_locked(self) -> bool:
        """Save without a request that could take the answer: log a failure and try again later."""
        try:
            flushed = self.m_flush_now()
            if flushed.m_is_ok():
                return True
            failed, reason = StateStoreConstants.MSG_AUTOSAVE_FAILED, flushed.m_get_message()
            RuntimeLog.s_Error(failed, RuntimeEventCategory.SETTINGS, reason=reason)
            self.m_drop_warnings((StateStoreConstants.MSG_AUTOSAVE_FAILED,))
            self.m_add_warning(f"{failed}: {reason}")
            is_final = flushed.m_get_code() == StatusCode.INVALID_PARAMETER
            if is_final:  # no repeat can save it, so the wait that m_flush_now restarted ends
                self.__m_timer.m_cancel()
            elif not self.__m_is_load_failed:  # that would fail forever
                self.__m_timer.m_schedule(self.__m_retry_sec)
                self.__m_retry_sec = min(
                    self.__m_retry_sec * 2, StateStoreConstants.AUTOSAVE_RETRY_MAX_SEC
                )
            return False
        except Exception:
            return False
        finally:
            pass

    def __m_replace_internal_locked(self, next_doc: UserSettingsDocument) -> bool:
        """Update in-memory document snapshot, mark dirty, and bump monotonic revision."""
        try:
            self.__m_document = next_doc
            self.__m_dirty = True
            self.__m_revision += 1
            return True
        except Exception:
            return False
        finally:
            pass

    def m_update_document(
        self,
        change: Callable[[UserSettingsDocument], ServiceResult[UserSettingsDocument]],
        saving: SettingsSaving = SettingsSaving.NOW,
    ) -> ServiceResult[UserSettingsDocument]:
        """Change the document in one step and save it; a refused change changes nothing."""
        try:
            with self.__m_changes, self.__m_lock:
                previous = self.__m_document
                prev_dirty, prev_revision = self.__m_dirty, self.__m_revision
                changed = change(previous)
                next_doc = changed.m_get_data()
                if changed.m_is_err() or next_doc is None:
                    return changed
                self.__m_replace_internal_locked(next_doc)
                if saving == SettingsSaving.SOON:
                    self.__m_schedule_debounced_flush_locked()
                    return changed
                flushed = self.m_flush_now()
                if flushed.m_is_err():
                    # What no file can hold would make every later save fail too.
                    unsavable = flushed.m_get_code() == StatusCode.INVALID_PARAMETER
                    if unsavable or saving == SettingsSaving.NOW:
                        self.__m_document = previous
                        self.__m_dirty, self.__m_revision = prev_dirty, prev_revision
                    return flushed.m_as_error()
                return ServiceResult.s_Ok(self.__m_document, changed.m_get_message())
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_UPDATE_FAILED
            )
        finally:
            pass

    def m_store_document(
        self, document: UserSettingsDocument, saving: SettingsSaving = SettingsSaving.NOW
    ) -> ServiceResult[UserSettingsDocument]:
        """Make a finished document the current one and save it; NOW_OR_NEXT if it is live."""
        try:
            return self.m_update_document(
                lambda _current: ServiceResult.s_Ok(document, StateStoreConstants.MSG_REPLACED),
                saving,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_REPLACE_FAILED
            )
        finally:
            pass

    def m_reset_to_defaults(self) -> ServiceResult[UserSettingsDocument]:
        """Restore factory defaults; the user's own and hidden equalizer presets stay.

        When they cannot be saved, the settings and the warnings stay as they were.
        """
        try:
            with self.__m_changes, self.__m_lock:
                fresh = self.__m_defaults.m_create().m_with_updates(
                    eq_presets=self.__m_document.m_get_eq_presets()
                )
                warnings, self.__m_warnings = self.__m_warnings, []
                reset = self.m_update_document(
                    lambda _current: ServiceResult.s_Ok(fresh, StateStoreConstants.MSG_RESET_OK)
                )
                if reset.m_is_err():
                    self.__m_warnings = warnings
                return reset
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_RESET_FAILED
            )
        finally:
            pass

    def m_flush_now(self) -> ServiceResult[bool]:
        """Cancel any pending debounce timer, stamp timestamp, and save via repository."""
        try:
            with self.__m_lock:
                if self.__m_is_load_failed:
                    return ServiceResult.s_Err(
                        StateStoreConstants.MSG_NOTHING_SAVED, code=StatusCode.ERROR, data=False
                    )
                was_waiting = self.__m_timer.m_is_waiting()
                self.__m_timer.m_cancel()
                now_iso = UtcClock.s_NowIso()
                stamped = self.__m_document.m_with_saved_timestamp(now_iso)
                save_res = self.__m_repository.m_save(stamped)
                if save_res.m_is_err():
                    # An unsaved change, or an earlier one that waits, still has to be written.
                    savable = save_res.m_get_code() != StatusCode.INVALID_PARAMETER
                    if was_waiting or (self.__m_dirty and savable):
                        self.__m_timer.m_schedule(self.__m_retry_sec)
                    return save_res.m_as_error(False)
                self.__m_document = stamped
                self.__m_dirty = False
                self.__m_save_count += 1
                self.__m_last_saved_iso = now_iso
                self.__m_retry_sec = StateStoreConstants.AUTOSAVE_RETRY_SEC
                self.m_drop_warnings((StateStoreConstants.MSG_AUTOSAVE_FAILED,))
                self.__m_add_notice_locked(self.__m_notice_after_save)
                self.__m_notice_after_save = ""
                outcome = save_res.m_get_data()
                note = "" if outcome is None else outcome.m_get_notice()
                if note:  # another file was in the way
                    self.m_add_warning(note)
                    self.__m_add_notice_locked(note)
                return ServiceResult.s_Ok(True, StateStoreConstants.MSG_FLUSHED)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_FLUSH_FAILED, data=False
            )
        finally:
            pass

    def m_shutdown(self) -> ServiceResult[bool]:
        """Mark store shut down, cancel pending timers, and flush dirty changes synchronously."""
        try:
            with self.__m_lock:
                self.__m_timer.m_close()
                if self.__m_dirty:
                    flushed = self.m_flush_now()
                    if flushed.m_is_err():
                        RuntimeLog.s_Error(
                            StateStoreConstants.MSG_SHUTDOWN_FAILED,
                            RuntimeEventCategory.SETTINGS,
                            reason=flushed.m_get_message(),
                        )
                    return flushed
                return ServiceResult.s_Ok(True, StateStoreConstants.MSG_SHUTDOWN_OK)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc,
                RuntimeEventCategory.SETTINGS,
                StateStoreConstants.MSG_SHUTDOWN_FAILED,
                data=False,
            )
        finally:
            pass
