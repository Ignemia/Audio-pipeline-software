"""Reads the preset library section of a settings file, for loading and for importing."""

from collections.abc import Callable

from src.config.eq_own_preset import EqOwnPreset
from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.config.eq_preset_library_model import EqPresetLibraryModel
from src.config.import_report_paths import ImportReportPaths
from src.config.settings_json_keys import SettingsJsonKeys
from src.diagnostics import LoggedFailure, RuntimeEventCategory


class EqPresetSectionReader:
    """Adds the usable entries of a section to a library and reports every refused one."""

    SECTION: str = SettingsJsonKeys.EQ_PRESETS

    def __init__(
        self,
        report_refused: Callable[[str, object, str], bool],
        report_applied: Callable[[str, object, object], bool] | None = None,
        can_rename: bool = False,
    ) -> None:
        """Keep where to report to.

        report_refused gets the path, the value and the reason; report_applied gets the path,
        the old and the new value. An entry takes the place of the preset that has its id; a
        second entry of the list with the same id is refused. can_rename gives a preset with
        the name of a built-in one another name instead of refusing it.
        """
        try:
            self.__m_report_refused: Callable[[str, object, str], bool] = report_refused
            self.__m_report_applied: Callable[[str, object, object], bool] | None = report_applied
            self.__m_can_rename: bool = can_rename
        except Exception as exc:
            raise ValueError("Failed to initialize EqPresetSectionReader") from exc
        finally:
            pass

    @staticmethod
    def s_ReadSaved(section: object, can_rename: bool = False) -> EqPresetLibraryModel:
        """Read the section of the settings file; the library names what was dropped.

        can_rename keeps the presets of the user when a new version of the app takes their name.
        """
        try:
            problems: list[str] = []

            def note_problem(path: str, _value: object, reason: str) -> bool:
                """Remember one refused part as text."""
                try:
                    problems.append(f"{path}: {reason}")
                    return True
                except Exception:
                    return False
                finally:
                    pass

            reader = EqPresetSectionReader(note_problem, can_rename=can_rename)
            library = reader.m_read(section, EqPresetLibraryModel())
            return EqPresetLibraryModel(
                library.m_get_own(), library.m_get_hidden_builtins(), problems
            )
        except Exception as exc:
            problem = LoggedFailure.s_Answer(
                EqPresetLibraryConstants.MSG_SECTION, exc, RuntimeEventCategory.SETTINGS
            ).m_get_message()
            return EqPresetLibraryModel(problems=(problem,))
        finally:
            pass

    def m_read(self, section: object, base: EqPresetLibraryModel) -> EqPresetLibraryModel:
        """Return base with the own presets and the hidden list of the section."""
        try:
            if section is None:
                return base
            if not isinstance(section, dict):
                self.__m_report_refused(self.SECTION, section, EqPresetLibraryConstants.MSG_SECTION)
                return base
            for key, value in section.items():
                if key not in (
                    EqPresetLibraryConstants.KEY_OWN,
                    EqPresetLibraryConstants.KEY_HIDDEN,
                ):
                    self.__m_report_refused(
                        ImportReportPaths.s_Join(self.SECTION, str(key)),
                        value,
                        EqPresetLibraryConstants.MSG_UNKNOWN_KEY,
                    )
            library = base
            if EqPresetLibraryConstants.KEY_OWN in section:
                library = self.__m_add_own(section[EqPresetLibraryConstants.KEY_OWN], library)
            if EqPresetLibraryConstants.KEY_HIDDEN in section:
                library = self.__m_take_hidden(
                    section[EqPresetLibraryConstants.KEY_HIDDEN], library
                )
            return library
        except Exception as exc:
            problem = LoggedFailure.s_Answer(
                EqPresetLibraryConstants.MSG_SECTION, exc, RuntimeEventCategory.SETTINGS
            ).m_get_message()
            self.__m_report_refused(self.SECTION, None, problem)
            return base
        finally:
            pass

    @staticmethod
    def c_ListTitles(entries: list[object]) -> list[str]:
        """Return the names in a list of saved presets, also of those that cannot be used."""
        try:
            titles = (
                entry.get(EqPresetLibraryConstants.KEY_TITLE)
                for entry in entries
                if isinstance(entry, dict)
            )
            return [title.strip() for title in titles if isinstance(title, str)]
        except Exception as exc:
            raise ValueError("Failed to list the preset names") from exc
        finally:
            pass

    def __m_add_own(self, entries: object, library: EqPresetLibraryModel) -> EqPresetLibraryModel:
        """Return library with every usable own preset of the list."""
        try:
            path = ImportReportPaths.s_Join(self.SECTION, EqPresetLibraryConstants.KEY_OWN)
            if not isinstance(entries, list):
                self.__m_report_refused(path, entries, EqPresetLibraryConstants.MSG_LIST)
                return library
            seen_ids: set[str] = set()
            for index, entry in enumerate(entries):
                entry_path = ImportReportPaths.s_Index(path, index)
                parsed = EqOwnPreset.s_FromDict(entry)
                preset = parsed.m_get_data()
                if parsed.m_is_err() or preset is None:
                    self.__m_report_refused(entry_path, entry, parsed.m_get_message())
                    continue
                preset_id = preset.m_get_id()
                existing = library.m_find_own(preset_id)
                if preset_id in seen_ids:
                    self.__m_report_refused(
                        entry_path, entry, EqPresetLibraryConstants.MSG_DUPLICATE_ID
                    )
                    continue
                if self.__m_can_rename and library.s_IsBuiltinTitle(preset.m_get_title()):
                    preset = library.m_with_free_title(preset, self.c_ListTitles(entries))
                added = library.m_with_own(preset)
                grown = added.m_get_data()
                if added.m_is_err() or grown is None:
                    self.__m_report_refused(entry_path, entry, added.m_get_message())
                    continue
                seen_ids.add(preset_id)
                library = grown
                if self.__m_report_applied is not None:
                    old_title = existing.m_get_title() if existing is not None else None
                    self.__m_report_applied(entry_path, old_title, preset.m_get_title())
            return library
        except Exception as exc:
            raise ValueError("Failed to read the own presets") from exc
        finally:
            pass

    def __m_take_hidden(
        self, preset_ids: object, library: EqPresetLibraryModel
    ) -> EqPresetLibraryModel:
        """Return library with this list of hidden built-in presets instead of its own."""
        try:
            path = ImportReportPaths.s_Join(self.SECTION, EqPresetLibraryConstants.KEY_HIDDEN)
            if not isinstance(preset_ids, list):
                self.__m_report_refused(path, preset_ids, EqPresetLibraryConstants.MSG_LIST)
                return library
            chosen = EqPresetLibraryModel(library.m_get_own())
            for index, preset_id in enumerate(preset_ids):
                changed = chosen.m_with_builtin_hidden(preset_id, True)
                grown = changed.m_get_data()
                if changed.m_is_err() or grown is None:
                    self.__m_report_refused(
                        ImportReportPaths.s_Index(path, index),
                        preset_id,
                        EqPresetLibraryConstants.MSG_UNKNOWN_HIDDEN,
                    )
                    continue
                chosen = grown
            accepted_hidden = chosen.m_get_hidden_builtins()
            if preset_ids and not accepted_hidden:
                return library
            before = library.m_get_hidden_builtins()
            if self.__m_report_applied is not None and accepted_hidden != before:
                self.__m_report_applied(path, list(before), list(accepted_hidden))
            return chosen
        except Exception as exc:
            raise ValueError("Failed to read the hidden presets") from exc
        finally:
            pass
