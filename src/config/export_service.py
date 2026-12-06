"""Audio-only settings export document projection for Task 21-001A manual settings transfer.

Plan: docs/plans/settings_export_import_plan.html (Views S21A-EXP-UML / S21A-EXP-ALGO /
S21A-EXP-DATA / S21A-EXP-DEC). The export is a filtered, stamped view of the canonical
``UserSettingsDocument.to_dict()`` sections, so ``SettingsSchemaMigrator.migrate()`` and
``UserSettingsDocument.from_dict()`` read an exported file without any new parser.
``ui`` (desktop window state) and ``graph.audition`` (transient monitor routing) are excluded by
the binding product decision, and ``saved_at_iso`` is replaced by ``exported_at_iso`` so an export
can never masquerade as the live ``settings.json``.
"""

from datetime import datetime
from enum import Enum
from typing import ClassVar

from src.config.schema import (
    DefaultSettingsFactory,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    UserSettingsDocument,
)
from src.dsp_core import ServiceResult, StatusCode


class SettingsExportSections(Enum):
    """Selectable export sections; member values are the request selectors, not payload keys."""

    GLOBAL = "global"
    NODES = "nodes"
    EDGES = "edges"
    POSITIONS = "positions"

    def get_selector(self) -> str:
        """Return the selector name a caller uses to request this section."""
        return str(self.value)

    def get_payload_key(self) -> str:
        """Return the canonical document key this section is written under."""
        if self == SettingsExportSections.GLOBAL:
            return SettingsJsonKeys.GLOBAL
        if self == SettingsExportSections.NODES:
            return SettingsJsonKeys.NODES
        if self == SettingsExportSections.EDGES:
            return SettingsJsonKeys.GRAPH
        return SettingsJsonKeys.LAYOUT

    @classmethod
    def get_ordered(cls) -> tuple["SettingsExportSections", ...]:
        """Return sections in canonical document emission order."""
        return (cls.GLOBAL, cls.NODES, cls.EDGES, cls.POSITIONS)

    @classmethod
    def get_names(cls, members: frozenset["SettingsExportSections"]) -> list[str]:
        """Return selector names for the supplied members in canonical order."""
        return [section.get_selector() for section in cls.get_ordered() if section in members]

    @classmethod
    def try_from_selector(cls, raw: object) -> "SettingsExportSections | None":
        """Resolve a selector string to a member, returning None when unrecognised."""
        if not isinstance(raw, str):
            return None
        norm = raw.strip().lower()
        for member in cls:
            if member.value == norm:
                return member
        return None

    @classmethod
    def resolve(cls, raw: object) -> tuple[frozenset["SettingsExportSections"], list[str]]:
        """Resolve a requested selector list, returning members and unrecognised names."""
        if raw is None:
            return (SettingsExportConstants.ALL_SECTIONS, [])
        items = raw if isinstance(raw, (list, tuple, set, frozenset)) else [raw]
        resolved: set[SettingsExportSections] = set()
        unknown: list[str] = []
        for item in items:
            member = cls.try_from_selector(item)
            if member is None:
                unknown.append(str(item))
            else:
                resolved.add(member)
        return (frozenset(resolved), unknown)


class SettingsExportConstants:
    """Envelope keys, filename templates, and export diagnostics; keeps literals out of bodies."""

    DOCUMENT_KIND: str = "document_kind"
    DOCUMENT_KIND_VALUE: str = "resonantaudio-settings"
    EXPORTED_AT_ISO: str = "exported_at_iso"
    SECTIONS: str = "sections"
    FILENAME_TEMPLATE: str = "resonantaudio-settings-v{version}-{date}.json"
    EXPORT_DATE_FORMAT: str = "%Y%m%d"
    HEADER_CONTENT_DISPOSITION: str = "Content-Disposition"
    CONTENT_DISPOSITION_TEMPLATE: str = "attachment; filename=\"{filename}\""
    JSON_SUFFIX: str = ".json"
    SLUG_SEPARATOR: str = "-"
    SUFFIX_ALLOWED_CHARS: str = "_."
    MAX_FILENAME_SUFFIX_CHARS: int = 12
    ALL_SECTIONS: ClassVar[frozenset[SettingsExportSections]] = frozenset(SettingsExportSections)

    MSG_EXPORT_OK: str = "Settings document exported"
    MSG_EMPTY_SECTION: str = "Settings export requested no recognised section"
    MSG_MISSING_SECTION: str = "Requested export section is absent from the settings document"
    MSG_UNKNOWN_SECTION: str = "Unrecognised export section ignored"


class SettingsExportService:
    """Projects the authoritative settings document into an audio-only shareable document."""

    def build_export_document(
        self,
        document: UserSettingsDocument,
        sections: frozenset[SettingsExportSections] = SettingsExportConstants.ALL_SECTIONS,
    ) -> ServiceResult[dict[str, object]]:
        """Build the stamped audio-only export document; ui and audition are never emitted."""
        if not sections:
            return ServiceResult.s_Err(
                SettingsExportConstants.MSG_EMPTY_SECTION,
                code=StatusCode.INVALID_PARAMETER,
            )

        full = document.to_dict()
        envelope: dict[str, object] = {
            SettingsExportConstants.DOCUMENT_KIND: SettingsExportConstants.DOCUMENT_KIND_VALUE,
            SettingsJsonKeys.SCHEMA_VERSION: document.get_schema_version(),
            SettingsJsonKeys.APP_VERSION: document.get_app_version(),
            SettingsExportConstants.EXPORTED_AT_ISO: DefaultSettingsFactory.utc_now_iso(),
            SettingsExportConstants.SECTIONS: SettingsExportSections.get_names(sections),
        }
        for section in SettingsExportSections.get_ordered():
            if section not in sections:
                continue
            payload = self._extract_section(section, full)
            if payload is None:
                return ServiceResult.s_Err(
                    f"{SettingsExportConstants.MSG_MISSING_SECTION}: "
                    f"{section.get_selector()}",
                    code=StatusCode.INVALID_PARAMETER,
                )
            envelope[section.get_payload_key()] = payload
        return ServiceResult.s_Ok(envelope, SettingsExportConstants.MSG_EXPORT_OK)

    def _extract_section(
        self,
        section: SettingsExportSections,
        full: dict[str, object],
    ) -> dict[str, object] | list[object] | None:
        """Return one canonical section of the document, trimmed to audio-setup content."""
        if section in (SettingsExportSections.GLOBAL, SettingsExportSections.NODES):
            block = full.get(section.get_payload_key())
            return dict(block) if isinstance(block, dict) else None

        parent_key = section.get_payload_key()
        parent = full.get(parent_key)
        if not isinstance(parent, dict):
            return None
        trimmed: dict[str, object] = {}
        if section == SettingsExportSections.EDGES:
            # 'audition' is transient monitor routing and is never exported.
            for child_key in (SettingsJsonKeys.ACTIVE_NODES, SettingsJsonKeys.EDGES):
                if child_key in parent:
                    trimmed[child_key] = parent[child_key]
            return trimmed

        for child_key in (SettingsJsonKeys.NODE_POSITIONS,):
            if child_key in parent:
                trimmed[child_key] = parent[child_key]
        return trimmed

    def build_filename(self, now_utc: datetime, suffix: str = "") -> str:
        """Render the download filename from the schema version and the UTC export date."""
        stem = SettingsExportConstants.FILENAME_TEMPLATE.format(
            version=SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
            date=now_utc.strftime(SettingsExportConstants.EXPORT_DATE_FORMAT),
        )
        label = self._sanitize_suffix(suffix)
        if not label:
            return stem
        return (
            stem.removesuffix(SettingsExportConstants.JSON_SUFFIX)
            + SettingsExportConstants.SLUG_SEPARATOR
            + label
            + SettingsExportConstants.JSON_SUFFIX
        )

    def _sanitize_suffix(self, raw: str) -> str:
        """Reduce a caller-supplied label to a bounded filename-safe slug."""
        if not isinstance(raw, str):
            return ""
        kept = "".join(
            char if (char.isalnum() or char in SettingsExportConstants.SUFFIX_ALLOWED_CHARS)
            else SettingsExportConstants.SLUG_SEPARATOR
            for char in raw.strip()
        )
        return kept.strip(SettingsExportConstants.SLUG_SEPARATOR)[
            : SettingsExportConstants.MAX_FILENAME_SUFFIX_CHARS
        ]

    def build_content_disposition(self, now_utc: datetime, suffix: str = "") -> str:
        """Render the Content-Disposition header value for the export filename."""
        return SettingsExportConstants.CONTENT_DISPOSITION_TEMPLATE.format(
            filename=self.build_filename(now_utc, suffix)
        )


__all__ = [
    "SettingsExportSections",
    "SettingsExportConstants",
    "SettingsExportService",
]
