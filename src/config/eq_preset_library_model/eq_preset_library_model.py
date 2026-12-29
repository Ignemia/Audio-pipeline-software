"""The saved equalizer preset library: own presets and hidden built-in ones."""

from collections.abc import Iterable

from src.config.eq_own_preset import EqOwnPreset
from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory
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
        """Keep the own presets, the hidden built-in ids and the problems found.

        problems names the saved entries that were dropped while reading.
        """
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

    def m_is_missing(self, active_preset: str | None) -> bool:
        """Return True when an equalizer's preset name means an own preset that is not here."""
        try:
            prefix = EqPresetLibraryConstants.ACTIVE_OWN_PREFIX
            if active_preset is None or not active_preset.startswith(prefix):
                return False
            return self.m_find_own(active_preset.removeprefix(prefix)) is None
        except Exception as exc:
            raise ValueError("Failed to look for the preset of the equalizer") from exc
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
            taken = (own.m_get_title() for own in self.__m_own if own.m_get_id() != own_id)
            return self.s_IsBuiltinTitle(title) or title.casefold() in {
                name.casefold() for name in taken
            }
        except Exception:
            return True
        finally:
            pass

    @staticmethod
    def s_IsBuiltinTitle(title: str) -> bool:
        """Return True when the app itself uses this name, ignoring case."""
        try:
            taken = [
                *EqPresetLibraryConstants.RESERVED_TITLES,
                *(preset.m_title for preset in EqPresetCatalog.s_List()),
            ]
            return title.casefold() in {name.casefold() for name in taken}
        except Exception:
            return True
        finally:
            pass

    def m_with_free_title(self, preset: EqOwnPreset, later: Iterable[str]) -> EqOwnPreset:
        """Return preset with a number behind its name; it is not used here nor in later."""
        try:
            coming = {name.casefold() for name in later}
            title = preset.m_get_title()
            for number in range(2, len(self.__m_own) + len(coming) + 3):
                suffix = EqPresetLibraryConstants.SECOND_TITLE_SUFFIX.format(number)
                room = EqPresetLibraryConstants.MAX_TITLE_CHARS - len(suffix)
                numbered = title[:room].rstrip() + suffix
                if numbered.casefold() in coming:
                    continue
                if not self.m_is_title_taken(numbered, preset.m_get_id()):
                    return preset.m_with_updates(title=numbered)
            return preset
        except Exception as exc:
            raise ValueError("Failed to find a free preset name") from exc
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
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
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
                    EqPresetLibraryConstants.MSG_UNKNOWN_ID, StatusCode.NOT_FOUND
                )
            if hidden and preset_id == EqPresetCatalog.FLAT_ID:
                return ServiceResult.s_Err(
                    EqPresetLibraryConstants.MSG_FLAT_VISIBLE, StatusCode.INVALID_PARAMETER
                )
            others = [old for old in self.__m_hidden if old != preset_id]
            chosen = [*others, preset_id] if hidden else others
            return ServiceResult.s_Ok(EqPresetLibraryModel(self.__m_own, chosen))
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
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
