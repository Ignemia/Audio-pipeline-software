"""The equalizer preset library as the API lists it."""

from src.config import EqPresetLibraryConstants, EqPresetLibraryModel
from src.dsp_nodes.eq import EqPresetCatalog


class EqPresetReport:
    """Writes the built-in and own presets for the page."""

    @staticmethod
    def s_Describe(library: EqPresetLibraryModel) -> dict[str, object]:
        """Return the built-in and own presets of a library."""
        try:
            hidden = library.m_get_hidden_builtins()
            return {
                EqPresetLibraryConstants.KEY_FREQUENCIES: list(EqPresetCatalog.FREQUENCIES),
                EqPresetLibraryConstants.KEY_PRESETS: [
                    {
                        EqPresetLibraryConstants.KEY_ID: preset.m_id,
                        EqPresetLibraryConstants.KEY_TITLE: preset.m_title,
                        EqPresetLibraryConstants.KEY_NOTE: preset.m_note,
                        EqPresetLibraryConstants.KEY_HIDDEN: preset.m_id in hidden,
                        EqPresetLibraryConstants.KEY_CURVES: {
                            pitch.value: [float(gain) for gain in gains]
                            for pitch, gains in preset.m_curves.items()
                        },
                    }
                    for preset in EqPresetCatalog.s_List()
                ],
                EqPresetLibraryConstants.KEY_OWN: [own.m_to_dict() for own in library.m_get_own()],
            }
        except Exception as exc:
            raise ValueError("Failed to list the equalizer presets") from exc
        finally:
            pass
