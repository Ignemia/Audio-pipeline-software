"""Saves, renames, hides and deletes equalizer presets in the settings file."""

from collections.abc import Callable
from uuid import uuid4

from src.config.eq_own_preset import EqOwnPreset
from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.config.eq_preset_library_model import EqPresetLibraryModel
from src.config.eq_preset_rules import EqPresetRules
from src.config.i_settings_document_store import ISettingsDocumentStore
from src.config.user_settings_document import UserSettingsDocument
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

    @staticmethod
    def c_View(library: EqPresetLibraryModel) -> dict[str, object]:
        """Return the built-in and own presets as the API lists them."""
        try:
            hidden = library.m_get_hidden_builtins()
            return {
                EqPresetLibraryConstants.KEY_FREQUENCIES: list(EqPresetCatalog.FREQUENCIES),
                EqPresetLibraryConstants.KEY_PRESETS: [
                    {
                        EqPresetLibraryConstants.KEY_ID: preset.m_id,
                        EqPresetLibraryConstants.KEY_TITLE: preset.m_title,
                        EqPresetLibraryConstants.KEY_NOTE: preset.m_note,
                        EqPresetLibraryConstants.KEY_HIDDEN: preset.m_id in hidden,
                        EqPresetLibraryConstants.KEY_CURVES: {
                            pitch.value: [float(gain) for gain in gains]
                            for pitch, gains in preset.m_curves.items()
                        },
                    }
                    for preset in EqPresetCatalog.s_List()
                ],
                EqPresetLibraryConstants.KEY_OWN: [own.m_to_dict() for own in library.m_get_own()],
            }
        except Exception as exc:
            raise ValueError("Failed to list the equalizer presets") from exc
        finally:
            pass

    def m_get_library(self) -> ServiceResult[dict[str, object]]:
        """Return the whole library."""
        try:
            library = self.__m_store.m_get_document_snapshot().m_get_eq_presets()
            return ServiceResult.s_Ok(self.c_View(library), EqPresetLibraryConstants.MSG_LISTED)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{EqPresetLibraryConstants.MSG_LIST_FAILED}: {exc}", StatusCode.ERROR
            )
        finally:
            pass

    def __m_commit(
        self, change: Callable[[UserSettingsDocument], ServiceResult[UserSettingsDocument]]
    ) -> ServiceResult[dict[str, object]]:
        """Apply change to the document, save it and return the new library."""
        try:
            saved = self.__m_store.m_update_document(change)
            document = saved.m_get_data()
            if saved.m_is_err() or document is None:
                return ServiceResult.s_Err(saved.m_get_message(), saved.m_get_code())
            view = self.c_View(document.m_get_eq_presets())
            return ServiceResult.s_Ok(view, saved.m_get_message())
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{EqPresetLibraryConstants.MSG_CHANGE_FAILED}: {exc}", StatusCode.ERROR
            )
        finally:
            pass

    def m_save(self, title: object, curve: object) -> ServiceResult[dict[str, object]]:
        """Keep curve as a new own preset; the library also names its saved_id."""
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
                        return ServiceResult.s_Err(added.m_get_message(), added.m_get_code())
                    return ServiceResult.s_Ok(
                        document.m_with_updates(eq_presets=library),
                        EqPresetLibraryConstants.MSG_SAVED,
                    )
                except Exception as exc:
                    return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
                finally:
                    pass

            result = self.__m_commit(add_preset)
            view = result.m_get_data()
            if result.m_is_err() or view is None:
                return result
            view[EqPresetLibraryConstants.KEY_SAVED_ID] = preset_id
            return ServiceResult.s_Ok(view, result.m_get_message())
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{EqPresetLibraryConstants.MSG_SAVE_FAILED}: {exc}", StatusCode.ERROR
            )
        finally:
            pass

    def m_update(
        self, preset_id: str, changes: dict[str, object]
    ) -> ServiceResult[dict[str, object]]:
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
                        return ServiceResult.s_Err(changed.m_get_message(), changed.m_get_code())
                    return ServiceResult.s_Ok(
                        document.m_with_updates(eq_presets=next_library),
                        EqPresetLibraryConstants.MSG_CHANGED
                    )
                except Exception as exc:
                    return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
                finally:
                    pass

            return self.__m_commit(change_preset)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{EqPresetLibraryConstants.MSG_CHANGE_FAILED}: {exc}", StatusCode.ERROR
            )
        finally:
            pass

    def m_delete(self, preset_id: str) -> ServiceResult[dict[str, object]]:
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
                    return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
                finally:
                    pass

            return self.__m_commit(remove_preset)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{EqPresetLibraryConstants.MSG_DELETE_FAILED}: {exc}", StatusCode.ERROR
            )
        finally:
            pass
