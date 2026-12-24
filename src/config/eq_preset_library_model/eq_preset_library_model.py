"""The saved equalizer preset library: own presets and hidden built-in ones."""

from collections.abc import Iterable

from src.config.eq_own_preset import EqOwnPreset
from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.config.settings_json_keys import SettingsJsonKeys
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.eq import EqPresetCatalog


class EqPresetLibraryModel:
    """Own presets in the order they were saved and the hidden built-in ids; never changed."""

    def __init__(
        self,
        own: Iterable[EqOwnPreset] = (),
        hidden_builtins: Iterable[str] = (),
        problems: Iterable[str] = (),
    ) -> None:
        """problems names the saved entries that were dropped while reading."""
        try:
            self.__m_own: tuple[EqOwnPreset, ...] = tuple(own)
            self.__m_hidden: tuple[str, ...] = tuple(dict.fromkeys(hidden_builtins))
            self.__m_problems: tuple[str, ...] = tuple(problems)
        except Exception as exc:
            raise ValueError("Failed to initialize EqPresetLibraryModel") from exc
        finally:
            pass

    def m_get_own(self) -> tuple[EqOwnPreset, ...]:
        """Return the own presets."""
        try:
            return self.__m_own
        except Exception:
            return ()
        finally:
            pass

    def m_find_own(self, preset_id: str) -> EqOwnPreset | None:
        """Return the own preset with this id, or None."""
        try:
            return next((own for own in self.__m_own if own.m_get_id() == preset_id), None)
        except Exception:
            return None
        finally:
            pass

    def m_get_hidden_builtins(self) -> tuple[str, ...]:
        """Return the ids of the hidden built-in presets."""
        try:
            return self.__m_hidden
        except Exception:
            return ()
        finally:
            pass

    def m_get_problems(self) -> tuple[str, ...]:
        """Return what was dropped while reading."""
        try:
            return self.__m_problems
        except Exception:
            return ()
        finally:
            pass

    def m_is_title_taken(self, title: str, own_id: str) -> bool:
        """Return True when a preset other than own_id has this name, ignoring case."""
        try:
            taken = [
                *EqPresetLibraryConstants.RESERVED_TITLES,
                *(preset.m_title for preset in EqPresetCatalog.s_List()),
                *(own.m_get_title() for own in self.__m_own if own.m_get_id() != own_id),
            ]
            return title.casefold() in {name.casefold() for name in taken}
        except Exception:
            return True
        finally:
            pass

    def m_with_own(self, preset: EqOwnPreset) -> ServiceResult["EqPresetLibraryModel"]:
        """Return the library with preset added, or put in place of the one with its id."""
        try:
            preset_id = preset.m_get_id()
            if self.m_is_title_taken(preset.m_get_title(), preset_id):
                return ServiceResult.s_Err(
                    EqPresetLibraryConstants.MSG_TITLE_TAKEN, StatusCode.INVALID_PARAMETER
                )
            if self.m_find_own(preset_id) is not None:
                own = tuple(
                    preset if old.m_get_id() == preset_id else old for old in self.__m_own
                )
            elif len(self.__m_own) >= EqPresetLibraryConstants.MAX_OWN:
                return ServiceResult.s_Err(
                    EqPresetLibraryConstants.MSG_LIMIT, StatusCode.INVALID_PARAMETER
                )
            else:
                own = (*self.__m_own, preset)
            return ServiceResult.s_Ok(EqPresetLibraryModel(own, self.__m_hidden))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_without_own(self, preset_id: str) -> "EqPresetLibraryModel":
        """Return the library without this own preset."""
        try:
            own = tuple(old for old in self.__m_own if old.m_get_id() != preset_id)
            return EqPresetLibraryModel(own, self.__m_hidden)
        except Exception as exc:
            raise ValueError("Failed to delete an own preset") from exc
        finally:
            pass

    def m_with_builtin_hidden(
        self, preset_id: str, hidden: bool
    ) -> ServiceResult["EqPresetLibraryModel"]:
        """Return the library with a built-in preset hidden or shown; Flat always shows."""
        try:
            if EqPresetCatalog.s_Find(preset_id) is None:
                return ServiceResult.s_Err(
                    EqPresetLibraryConstants.MSG_UNKNOWN_ID, StatusCode.INVALID_PARAMETER
                )
            if hidden and preset_id == EqPresetLibraryConstants.FIXED_PRESET_ID:
                return ServiceResult.s_Err(
                    EqPresetLibraryConstants.MSG_FLAT_VISIBLE, StatusCode.INVALID_PARAMETER
                )
            others = [old for old in self.__m_hidden if old != preset_id]
            chosen = [*others, preset_id] if hidden else others
            return ServiceResult.s_Ok(EqPresetLibraryModel(self.__m_own, chosen))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Return the form used in the settings file."""
        try:
            return {
                EqPresetLibraryConstants.KEY_OWN: [own.m_to_dict() for own in self.__m_own],
                EqPresetLibraryConstants.KEY_HIDDEN: list(self.__m_hidden),
            }
        except Exception as exc:
            raise ValueError("Failed to serialize the preset library") from exc
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: object) -> "EqPresetLibraryModel":
        """Read the saved section; a bad entry is dropped and named, the rest is kept."""
        try:
            keys = EqPresetLibraryConstants
            section = SettingsJsonKeys.EQ_PRESETS
            if raw is None:
                return EqPresetLibraryModel()
            if not isinstance(raw, dict):
                return EqPresetLibraryModel(problems=(f"{section}: {keys.MSG_SECTION}",))
            problems = [
                f"{section}.{key}: {keys.MSG_UNKNOWN_KEY}"
                for key in raw
                if key not in (keys.KEY_OWN, keys.KEY_HIDDEN)
            ]
            library = EqPresetLibraryModel()
            saved_own = raw.get(keys.KEY_OWN, [])
            if not isinstance(saved_own, list):
                problems.append(f"{section}.{keys.KEY_OWN}: {keys.MSG_LIST}")
                saved_own = []
            for index, entry in enumerate(saved_own):
                where = f"{section}.{keys.KEY_OWN}[{index}]"
                parsed = EqOwnPreset.s_FromDict(entry)
                preset = parsed.m_get_data()
                if parsed.m_is_err() or preset is None:
                    problems.append(f"{where}: {parsed.m_get_message()}")
                    continue
                if library.m_find_own(preset.m_get_id()) is not None:
                    problems.append(f"{where}: {keys.MSG_DUPLICATE_ID}")
                    continue
                added = library.m_with_own(preset)
                grown = added.m_get_data()
                if added.m_is_err() or grown is None:
                    problems.append(f"{where}: {added.m_get_message()}")
                    continue
                library = grown
            saved_hidden = raw.get(keys.KEY_HIDDEN, [])
            if not isinstance(saved_hidden, list):
                problems.append(f"{section}.{keys.KEY_HIDDEN}: {keys.MSG_LIST}")
                saved_hidden = []
            for index, preset_id in enumerate(saved_hidden):
                changed = library.m_with_builtin_hidden(preset_id, True)
                grown = changed.m_get_data()
                if changed.m_is_err() or grown is None:
                    where = f"{section}.{keys.KEY_HIDDEN}[{index}]"
                    problems.append(f"{where}: {keys.MSG_UNKNOWN_HIDDEN}")
                    continue
                library = grown
            return EqPresetLibraryModel(
                library.m_get_own(), library.m_get_hidden_builtins(), problems
            )
        except Exception as exc:
            return EqPresetLibraryModel(problems=(f"{SettingsJsonKeys.EQ_PRESETS}: {exc}",))
        finally:
            pass
