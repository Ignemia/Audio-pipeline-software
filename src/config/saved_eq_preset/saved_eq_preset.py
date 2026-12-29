"""What saving a new equalizer preset gives back."""

from dataclasses import dataclass

from src.config.eq_preset_library_model import EqPresetLibraryModel


@dataclass(frozen=True, slots=True)
class SavedEqPreset:
    """The library after the save, and the id of the new preset in it."""

    m_library: EqPresetLibraryModel
    m_preset_id: str
