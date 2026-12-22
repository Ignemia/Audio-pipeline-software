"""Shared enumerations for ResonantAudio configuration, storage, export, and import."""

from enum import Enum

from src.config.settings_json_keys import SettingsJsonKeys


class RuntimeEnvironmentMode(Enum):
    """Execution environment mode controlling full workstation vs implemented-only nodes."""

    FULL_WORKSTATION = "full_workstation"
    IMPLEMENTED_ONLY = "implemented_only"


class HardwareTier(Enum):
    """Hardware tier presets controlling AI denoise recommendations."""

    BUDGET = "budget"
    MID = "mid"
    HIGH = "high"

    @classmethod
    def s_TryFromStr(cls, raw: object) -> "HardwareTier | None":
        """Parse raw string into HardwareTier, returning None if unrecognized."""
        try:
            if not isinstance(raw, str):
                return None
            norm = raw.strip().lower()
            for member in cls:
                if member.value == norm:
                    return member
            return None
        except Exception:
            return None
        finally:
            pass

    @classmethod
    def s_FromStr(cls, raw: object) -> "HardwareTier":
        """Normalize raw string into a valid HardwareTier, defaulting to HIGH."""
        try:
            parsed = cls.s_TryFromStr(raw)
            if parsed is not None:
                return parsed
            return cls.HIGH
        except Exception:
            return cls.HIGH
        finally:
            pass


class UsageProfile(Enum):
    """Answer to "What do you mostly do?"; NOT_ASKED shows the question at the next start."""

    NOT_ASKED = ""
    SKIPPED = "skipped"
    LIGHT_GAMING = "light_gaming"
    STUDIO_STREAMING = "studio_streaming"
    GAME_STREAMING = "game_streaming"
    NOISY_HEADSET = "noisy_headset"
    MEETINGS = "meetings"
    CALLS_AND_CARE = "calls_and_care"

    @classmethod
    def s_TryFromStr(cls, raw: object) -> "UsageProfile | None":
        """Return the profile for an id, or None."""
        try:
            return cls(raw) if isinstance(raw, str) else None
        except Exception:
            return None
        finally:
            pass


class OverarchingPresetId(Enum):
    """Pipeline-wide overarching vocal preset identifiers matching mockup.js."""

    CLOSE_BALANCED = "close_balanced"
    CLOSE_NOISY = "close_noisy"
    CLOSE_CONSTRUCTION = "close_construction"
    FAR_QUIET = "far_quiet"
    FAR_NOISY = "far_noisy"
    BROADCAST_PRO = "broadcast_pro"
    CUSTOM = "custom"

    @classmethod
    def s_TryFromStr(cls, raw: object) -> "OverarchingPresetId | None":
        """Parse raw string into OverarchingPresetId, returning None if unrecognized."""
        try:
            if not isinstance(raw, str):
                return None
            norm = raw.strip().lower()
            for member in cls:
                if member.value == norm:
                    return member
            return None
        except Exception:
            return None
        finally:
            pass

    @classmethod
    def s_FromStr(cls, raw: object) -> "OverarchingPresetId":
        """Normalize raw string into OverarchingPresetId, defaulting to CLOSE_BALANCED."""
        try:
            parsed = cls.s_TryFromStr(raw)
            if parsed is not None:
                return parsed
            return cls.CLOSE_BALANCED
        except Exception:
            return cls.CLOSE_BALANCED
        finally:
            pass


class StorageOrigin(Enum):
    """Source from which the active settings document was loaded."""

    DISK_PRIMARY = "disk_primary"
    DISK_BACKUP = "disk_backup"
    FACTORY_DEFAULTS = "factory_defaults"
    MEMORY = "memory"


class SettingsExportSections(Enum):
    """Selectable export sections; member values are the request selectors, not payload keys."""

    GLOBAL = "global"
    NODES = "nodes"
    EDGES = "edges"
    POSITIONS = "positions"

    def m_get_selector(self) -> str:
        """Return the selector name a caller uses to request this section."""
        try:
            return str(self.value)
        except Exception:
            return ""
        finally:
            pass

    def m_get_payload_key(self) -> str:
        """Return the canonical document key this section is written under."""
        try:
            if self == SettingsExportSections.GLOBAL:
                return SettingsJsonKeys.GLOBAL
            if self == SettingsExportSections.NODES:
                return SettingsJsonKeys.NODES
            if self == SettingsExportSections.EDGES:
                return SettingsJsonKeys.GRAPH
            return SettingsJsonKeys.LAYOUT
        except Exception:
            return SettingsJsonKeys.LAYOUT
        finally:
            pass

    @classmethod
    def s_GetOrdered(cls) -> tuple["SettingsExportSections", ...]:
        """Return sections in canonical document emission order."""
        try:
            return (cls.GLOBAL, cls.NODES, cls.EDGES, cls.POSITIONS)
        except Exception:
            return ()
        finally:
            pass

    @classmethod
    def s_GetNames(cls, members: frozenset["SettingsExportSections"]) -> list[str]:
        """Return selector names for the supplied members in canonical order."""
        try:
            return [
                section.m_get_selector() for section in cls.s_GetOrdered() if section in members
            ]
        except Exception:
            return []
        finally:
            pass

    @classmethod
    def s_TryFromSelector(cls, raw: object) -> "SettingsExportSections | None":
        """Resolve a selector string to a member, returning None when unrecognised."""
        try:
            if not isinstance(raw, str):
                return None
            norm = raw.strip().lower()
            for member in cls:
                if member.value == norm:
                    return member
            return None
        except Exception:
            return None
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
                member = cls.s_TryFromSelector(item)
                if member is None:
                    unknown.append(str(item))
                else:
                    resolved.add(member)
            return (frozenset(resolved), unknown)
        except Exception:
            return (frozenset(), [])
        finally:
            pass


class ImportAction(Enum):
    """Disposition recorded for every field a tolerant settings import examined."""

    APPLIED = "applied"
    CLAMPED = "clamped"
    REJECTED = "rejected"
    SKIPPED = "skipped"

    def m_get_label(self) -> str:
        """Return the human-readable group heading rendered for this action."""
        try:
            labels = {
                "applied": "Applied",
                "clamped": "Clamped",
                "rejected": "Rejected",
                "skipped": "Skipped",
            }
            return labels.get(self.value, "Skipped")
        except Exception:
            return "Skipped"
        finally:
            pass

    def m_get_ui_class(self) -> str:
        """Return the CSS modifier class the UI applies to this action's rows."""
        try:
            classes = {
                "applied": "import-applied",
                "clamped": "import-clamped",
                "rejected": "import-rejected",
                "skipped": "import-skipped",
            }
            return classes.get(self.value, "import-skipped")
        except Exception:
            return "import-skipped"
        finally:
            pass


class ImportFieldKind(Enum):
    """Shape of an accepted value space; decides parse, clamp, and the bad-type wording."""

    FLOAT_RANGE = "float"
    INT_RANGE = "int"
    BOOL = "bool"
    ENUM = "enum"
    STRING = "string"
    NUMBER_LIST = "number_list"
    TEXT_LIST = "text_list"
