"""Lookup shared by the preset lists of the filters."""

from typing import ClassVar


class PresetCatalog:
    """A subclass only fills PRESETS: preset id -> parameter values."""

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {}

    @classmethod
    def c_GetPreset(cls, preset_id: object) -> dict[str, object] | None:
        """Return a copy of a preset's values, or None; case and outer spaces do not matter."""
        try:
            if not isinstance(preset_id, str):
                return None
            found = cls.PRESETS.get(preset_id.strip().lower())
            return None if found is None else dict(found)
        except Exception:
            return None
        finally:
            pass

    @classmethod
    def c_ListPresetIds(cls) -> tuple[str, ...]:
        """Return the preset ids in display order."""
        try:
            return tuple(cls.PRESETS)
        except Exception:
            return ()
        finally:
            pass
