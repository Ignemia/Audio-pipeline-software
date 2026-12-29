"""What reading a settings object gave."""

from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class ParsedSettings:
    """The document with defaults for every part that cannot be used, and the list of those."""

    def __init__(
        self,
        document: UserSettingsDocument,
        refused: tuple[str, ...] = (),
        refused_presets: tuple[str, ...] = (),
        upgraded: bool = False,
        notes: tuple[str, ...] = (),
    ) -> None:
        """Every refused part is the reason with the place.

        refused_presets also names own presets that were only given another name.
        notes tell the user what was replaced while reading.
        """
        try:
            self.__m_document: UserSettingsDocument = document
            self.__m_refused: tuple[str, ...] = refused
            self.__m_refused_presets: tuple[str, ...] = refused_presets
            self.__m_upgraded: bool = upgraded
            self.__m_notes: tuple[str, ...] = notes
        except Exception as exc:
            raise ValueError("Failed to initialize ParsedSettings") from exc
        finally:
            pass

    def m_get_document(self) -> UserSettingsDocument:
        """Return the usable settings."""
        try:
            return self.__m_document
        except Exception as exc:
            raise RuntimeError("Failed to read the settings document") from exc
        finally:
            pass

    def m_get_refused(self) -> tuple[str, ...]:
        """Return the parts that got a default; the equalizer presets keep their own list."""
        try:
            return self.__m_refused
        except Exception as exc:
            raise RuntimeError("Failed to read the refused parts") from exc
        finally:
            pass

    def m_get_notes(self) -> tuple[str, ...]:
        """Return what the user should know about values that were replaced."""
        try:
            return self.__m_notes
        except Exception as exc:
            raise RuntimeError("Failed to read the notes") from exc
        finally:
            pass

    def m_was_upgraded(self) -> bool:
        """Return True when the object is not what this version would have saved."""
        try:
            return self.__m_upgraded
        except Exception as exc:
            raise RuntimeError("Failed to read the upgrade flag") from exc
        finally:
            pass

    def m_as_complete(self) -> ServiceResult[UserSettingsDocument]:
        """Return the document, or an error that names every refused part."""
        try:
            problems = (*self.__m_refused, *self.__m_refused_presets)
            if problems:
                return ServiceResult.s_Err("; ".join(problems), code=StatusCode.INVALID_PARAMETER)
            return ServiceResult.s_Ok(self.__m_document)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass
