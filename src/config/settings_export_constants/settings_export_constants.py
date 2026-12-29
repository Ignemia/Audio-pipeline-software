"""Envelope keys, filename templates, and export diagnostics."""

from typing import ClassVar

from src.config.settings_export_constants.enums import SettingsExportSections


class SettingsExportConstants:
    """Envelope keys, filename templates, and export diagnostics."""

    FILE_STEM: str = "simplyvoice-settings"  # also the fallback name the page uses
    DOCUMENT_KIND: str = "document_kind"
    DOCUMENT_KIND_VALUE: str = FILE_STEM
    EXPORTED_AT_ISO: str = "exported_at_iso"
    SECTIONS: str = "sections"
    FILENAME_TEMPLATE: str = FILE_STEM + "-v{version}-{date}.json"
    FALLBACK_FILENAME: str = f"{FILE_STEM}.json"  # when no dated name can be built
    EXPORT_DATE_FORMAT: str = "%Y%m%d"
    HEADER_CONTENT_DISPOSITION: str = "Content-Disposition"
    CONTENT_DISPOSITION_TEMPLATE: str = 'attachment; filename="{filename}"'
    JSON_SUFFIX: str = ".json"
    SLUG_SEPARATOR: str = "-"
    SUFFIX_ALLOWED_CHARS: str = "_."
    MAX_FILENAME_SUFFIX_CHARS: int = 12
    ALL_SECTIONS: ClassVar[frozenset[SettingsExportSections]] = frozenset(SettingsExportSections)

    MSG_EXPORT_OK: str = "Settings document exported"
    MSG_EMPTY_SECTION: str = "Settings export requested no recognised section"
    MSG_MISSING_SECTION: str = "Requested export section is absent from the settings document"
    MSG_UNKNOWN_SECTION: str = "Unrecognised export section ignored"

