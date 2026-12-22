# ruff: noqa: ARG002, ARG004  (M14 contract skeleton; removed with the implementation)
"""Preset curves of the eq node."""


class EqPresetCatalog:
    """Preset curves of the eq node."""

    @staticmethod
    def s_GetPreset(preset_id: str) -> dict[str, object] | None:
        """Return the preset values."""
        try:
            return None
        except Exception:
            return None
        finally:
            pass
