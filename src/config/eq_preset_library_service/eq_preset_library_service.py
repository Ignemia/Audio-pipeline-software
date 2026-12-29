"""Saves, renames, hides and deletes equalizer presets in the settings file."""

from collections.abc import Callable
from uuid import uuid4

from src.config.eq_own_preset import EqOwnPreset
from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.config.eq_preset_library_model import EqPresetLibraryModel
from src.config.eq_preset_rules import EqPresetRules
from src.config.i_settings_document_store import ISettingsDocumentStore
from src.config.saved_eq_preset import SavedEqPreset
from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import NodeIds, ServiceResult, StatusCode
from src.dsp_nodes.eq import EqPresetCatalog


class EqPresetLibraryService:
    """Lists and changes the equalizer presets of the saved settings.

    Every change is made and saved in one step; a refused change leaves all as it was.
    """

    def __init__(self, state_store: ISettingsDocumentStore) -> None:
        """Keep the store that owns the settings document."""
        try:
            self.__m_store: ISettingsDocumentStore = state_store
        except Exception as exc:
            raise RuntimeError("Failed to initialize EqPresetLibraryService") from exc
        finally:
            pass

    def m_get_library(self) -> ServiceResult[EqPresetLibraryModel]:
        """Return the whole library."""
        try:
            library = self.__m_store.m_get_document_snapshot().m_get_eq_presets()
            return ServiceResult.s_Ok(library, EqPresetLibraryConstants.MSG_LISTED)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, EqPresetLibraryConstants.MSG_LIST_FAILED
            )
        finally:
            pass

    def __m_commit(
        self, change: Callable[[UserSettingsDocument], ServiceResult[UserSettingsDocument]]
    ) -> ServiceResult[EqPresetLibraryModel]:
        """Apply change to the document, save it and return the new library."""
        try:
            saved = self.__m_store.m_update_document(change)
            document = saved.m_get_data()
            if saved.m_is_err() or document is None:
                return saved.m_as_error()
            return ServiceResult.s_Ok(document.m_get_eq_presets(), saved.m_get_message())
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, EqPresetLibraryConstants.MSG_CHANGE_FAILED
            )
        finally:
            pass

    def m_save(self, title: object, curve: object) -> ServiceResult[SavedEqPreset]:
        """Keep curve as a new own preset; return the library and the id of the new preset."""
        try:
            invalid = StatusCode.INVALID_PARAMETER
            title_res = EqPresetRules.s_CheckTitle(title)
            name = title_res.m_get_data()
            if title_res.m_is_err() or name is None:
                return ServiceResult.s_Err(title_res.m_get_message(), invalid)
            curve_res = EqPresetRules.s_CheckCurve(curve)
            checked = curve_res.m_get_data()
            if curve_res.m_is_err() or checked is None:
                return ServiceResult.s_Err(curve_res.m_get_message(), invalid)
            preset_id = f"{EqPresetLibraryConstants.OWN_ID_PREFIX}{uuid4().hex}"
            preset = EqOwnPreset(preset_id, name, checked)

            def add_preset(
                document: UserSettingsDocument,
            ) -> ServiceResult[UserSettingsDocument]:
                """Put the new preset into the library."""
                try:
                    added = document.m_get_eq_presets().m_with_own(preset)
                    library = added.m_get_data()
                    if added.m_is_err() or library is None:
                        return added.m_as_error()
                    return ServiceResult.s_Ok(
                        document.m_with_updates(eq_presets=library),
                        EqPresetLibraryConstants.MSG_SAVED,
                    )
                except Exception as exc:
                    return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
                finally:
                    pass

            result = self.__m_commit(add_preset)
            library = result.m_get_data()
            if result.m_is_err() or library is None:
                return result.m_as_error()
            return ServiceResult.s_Ok(SavedEqPreset(library, preset_id), result.m_get_message())
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, EqPresetLibraryConstants.MSG_SAVE_FAILED
            )
        finally:
            pass

    def m_update(
        self, preset_id: str, changes: dict[str, object]
    ) -> ServiceResult[EqPresetLibraryModel]:
        """Apply "title", "hidden" or both; neither is applied when one of them is refused."""
        try:
            invalid = StatusCode.INVALID_PARAMETER
            editable = {EqPresetLibraryConstants.KEY_TITLE, EqPresetLibraryConstants.KEY_HIDDEN}
            if not changes or not set(changes) <= editable:
                return ServiceResult.s_Err(EqPresetLibraryConstants.MSG_NO_CHANGE, invalid)
            hidden = changes.get(EqPresetLibraryConstants.KEY_HIDDEN)
            if EqPresetLibraryConstants.KEY_HIDDEN in changes and not isinstance(hidden, bool):
                return ServiceResult.s_Err(EqPresetLibraryConstants.MSG_HIDDEN_FLAG, invalid)
            name: str | None = None
            if EqPresetLibraryConstants.KEY_TITLE in changes:
                title_res = EqPresetRules.s_CheckTitle(changes[EqPresetLibraryConstants.KEY_TITLE])
                name = title_res.m_get_data()
                if title_res.m_is_err() or name is None:
                    return ServiceResult.s_Err(title_res.m_get_message(), invalid)

            def change_preset(
                document: UserSettingsDocument,
            ) -> ServiceResult[UserSettingsDocument]:
                """Rename or hide the preset that has this id."""
                try:
                    library = document.m_get_eq_presets()
                    own = library.m_find_own(preset_id)
                    if own is not None:
                        flag = hidden if isinstance(hidden, bool) else None
                        changed = library.m_with_own(own.m_with_updates(name, flag))
                    elif EqPresetCatalog.s_Find(preset_id) is None:
                        return ServiceResult.s_Err(
                            EqPresetLibraryConstants.MSG_UNKNOWN_ID, StatusCode.NOT_FOUND
                        )
                    elif name is not None:
                        return ServiceResult.s_Err(
                            EqPresetLibraryConstants.MSG_RENAME_BUILTIN, invalid
                        )
                    else:
                        changed = library.m_with_builtin_hidden(preset_id, bool(hidden))
                    next_library = changed.m_get_data()
                    if changed.m_is_err() or next_library is None:
                        return changed.m_as_error()
                    return ServiceResult.s_Ok(
                        document.m_with_updates(eq_presets=next_library),
                        EqPresetLibraryConstants.MSG_CHANGED
                    )
                except Exception as exc:
                    return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
                finally:
                    pass

            return self.__m_commit(change_preset)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, EqPresetLibraryConstants.MSG_CHANGE_FAILED
            )
        finally:
            pass

    def m_delete(self, preset_id: str) -> ServiceResult[EqPresetLibraryModel]:
        """Delete an own preset; an equalizer that showed it keeps its curve as Custom."""
        try:

            def remove_preset(
                document: UserSettingsDocument,
            ) -> ServiceResult[UserSettingsDocument]:
                """Take the preset out and drop the equalizer's reference to it."""
                try:
                    library = document.m_get_eq_presets()
                    if library.m_find_own(preset_id) is None:
                        if EqPresetCatalog.s_Find(preset_id) is None:
                            return ServiceResult.s_Err(
                                EqPresetLibraryConstants.MSG_UNKNOWN_ID, StatusCode.NOT_FOUND
                            )
                        return ServiceResult.s_Err(
                            EqPresetLibraryConstants.MSG_DELETE_BUILTIN,
                            StatusCode.INVALID_PARAMETER,
                        )
                    nodes = document.m_get_nodes()
                    equalizer = nodes.get(NodeIds.EQ)
                    reference = f"{EqPresetLibraryConstants.ACTIVE_OWN_PREFIX}{preset_id}"
                    if equalizer is not None and equalizer.m_get_active_preset() == reference:
                        nodes[NodeIds.EQ] = equalizer.m_with_updates(active_preset=None)
                    next_document = document.m_with_updates(
                        nodes=nodes, eq_presets=library.m_without_own(preset_id)
                    )
                    return ServiceResult.s_Ok(next_document, EqPresetLibraryConstants.MSG_DELETED)
                except Exception as exc:
                    return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
                finally:
                    pass

            return self.__m_commit(remove_preset)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, EqPresetLibraryConstants.MSG_DELETE_FAILED
            )
        finally:
            pass
