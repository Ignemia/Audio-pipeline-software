"""One licensed audio clip of the training manifest."""

from tools.app_log import AppLog
from tools.vad_training.enums import ManifestRole, VocalStyle
from tools.vad_training.vad_training_constants import VadTrainingConstants as K


class ManifestEntry:
    """Path, provenance and label role of a clip; shippable only for CC0 / CC-BY licences."""

    __slots__ = (
        "m_path",
        "m_source",
        "m_licence",
        "m_role",
        "m_speaker_id",
        "m_attribution",
        "m_style",
    )

    def __init__(
        self,
        path: str,
        source: str,
        licence: str,
        role: ManifestRole,
        speaker_id: str = "",
        attribution: str = "",
        style: VocalStyle = VocalStyle.UNSPECIFIED,
    ) -> None:
        """Store the clip metadata."""
        try:
            self.m_path: str = path
            self.m_source: str = source
            self.m_licence: str = licence
            self.m_role: ManifestRole = role
            self.m_speaker_id: str = speaker_id or path
            self.m_attribution: str = attribution
            self.m_style: VocalStyle = style
        except Exception as exc:
            raise ValueError(f"Invalid ManifestEntry: {exc}") from exc
        finally:
            pass

    def m_is_shippable(self) -> bool:
        """Return True when weights trained on this clip may be released (D4)."""
        try:
            return self.m_licence in K.SHIPPABLE_LICENSES
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_to_dict(self) -> dict[str, str]:
        """Serialize for the manifest JSON."""
        try:
            return {
                "path": self.m_path,
                "source": self.m_source,
                "licence": self.m_licence,
                "role": self.m_role.value,
                "speaker_id": self.m_speaker_id,
                "attribution": self.m_attribution,
                "style": self.m_style.value,
            }
        except Exception as exc:
            return AppLog.s_Handled(exc, {})
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: dict[str, object]) -> "ManifestEntry":
        """Parse one manifest record; raises ValueError on a missing or unknown field."""
        try:
            return ManifestEntry(
                str(raw["path"]),
                str(raw["source"]),
                str(raw["licence"]),
                ManifestRole(str(raw["role"])),
                str(raw.get("speaker_id", "")),
                str(raw.get("attribution", "")),
                VocalStyle(str(raw.get("style", VocalStyle.UNSPECIFIED.value))),
            )
        except Exception as exc:
            raise ValueError(f"Invalid manifest record: {exc}") from exc
        finally:
            pass
