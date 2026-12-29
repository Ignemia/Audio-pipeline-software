"""The selectable sections of a settings export."""

from src.common import TextEnum
from src.config.settings_json_keys import SettingsJsonKeys


class SettingsExportSections(TextEnum):
    """Selectable export sections; member values are the request selectors, not payload keys."""

    GLOBAL = "global"
    NODES = "nodes"
    EDGES = "edges"
    POSITIONS = "positions"
    EQ_PRESETS = "eq_presets"

    def m_get_payload_key(self) -> str:
        """Return the canonical document key this section is written under."""
        try:
            if self == SettingsExportSections.GLOBAL:
                return SettingsJsonKeys.GLOBAL
            if self == SettingsExportSections.NODES:
                return SettingsJsonKeys.NODES
            if self == SettingsExportSections.EDGES:
                return SettingsJsonKeys.GRAPH
            if self == SettingsExportSections.EQ_PRESETS:
                return SettingsJsonKeys.EQ_PRESETS
            return SettingsJsonKeys.LAYOUT
        except Exception:
            return SettingsJsonKeys.LAYOUT
        finally:
            pass

    @classmethod
    def s_GetNames(cls, members: frozenset["SettingsExportSections"]) -> list[str]:
        """Return selector names for the supplied members in canonical order."""
        try:
            return [section.value for section in cls if section in members]
        except Exception:
            return []
        finally:
            pass

    @classmethod
    def s_Resolve(cls, raw: object) -> tuple[frozenset["SettingsExportSections"], list[str]]:
        """Resolve a requested selector list, returning members and unrecognised names."""
        try:
            if raw is None:
                return (frozenset(cls), [])
            items = raw if isinstance(raw, (list, tuple, set, frozenset)) else [raw]
            resolved: set[SettingsExportSections] = set()
            unknown: list[str] = []
            for item in items:
                member = cls.s_TryFromStr(item)
                if member is None:
                    unknown.append(str(item))
                else:
                    resolved.add(member)
            return (frozenset(resolved), unknown)
        except Exception:
            return (frozenset(), [])
        finally:
            pass
