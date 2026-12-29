"""Settings documents made from plain objects."""

from src.config import SettingsDocumentReader, UserSettingsDocument


class ParsedDocument:
    """Reads an object as the app reads a settings file of the current version."""

    @staticmethod
    def s_Of(raw: dict[str, object] | None) -> UserSettingsDocument:
        """Return the document; parts that cannot be used have their defaults."""
        try:
            assert raw is not None
            parsed = SettingsDocumentReader.s_Parse(raw).m_get_data()
            assert parsed is not None
            return parsed.m_get_document()
        except Exception:
            raise
        finally:
            pass
