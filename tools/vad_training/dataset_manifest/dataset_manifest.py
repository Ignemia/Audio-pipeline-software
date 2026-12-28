"""Licence-aware manifest of training clips: shippable flag, FSD50K filtering, attribution."""

import json
from pathlib import Path

from src.dsp_core import ServiceResult, StatusCode
from tools.app_log import AppLog
from tools.vad_training.enums import ManifestRole
from tools.vad_training.manifest_entry import ManifestEntry
from tools.vad_training.vad_training_constants import VadTrainingConstants as K


class DatasetManifest:
    """Collects ManifestEntry rows; release builds only ever see the shippable subset."""

    def __init__(self) -> None:
        """Start empty."""
        try:
            self.__m_entries: list[ManifestEntry] = []
        except Exception as exc:
            raise RuntimeError("Failed to initialize DatasetManifest") from exc
        finally:
            pass

    @staticmethod
    def s_RoleForFsd50kLabels(labels: list[str]) -> ManifestRole | None:
        """SINGING for singing classes, None (drop) for any other human voice, else NOISE."""
        try:
            names = set(labels)
            if names & K.FSD50K_SINGING_CLASSES:
                return ManifestRole.SINGING
            if names & K.FSD50K_VOICE_CLASSES:
                return None
            return ManifestRole.NOISE
        except Exception as exc:
            return AppLog.s_Handled(exc, None)
        finally:
            pass

    def m_add(self, entry: ManifestEntry) -> bool:
        """Append one entry."""
        try:
            self.__m_entries.append(entry)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_add_fsd50k_clip(
        self, path: str, licence: str, labels: list[str], attribution: str = ""
    ) -> bool:
        """Add an FSD50K clip when its licence allows release and it is not a speech negative."""
        try:
            role = DatasetManifest.s_RoleForFsd50kLabels(labels)
            if role is None or licence not in K.SHIPPABLE_LICENSES:
                return False
            return self.m_add(ManifestEntry(path, K.FSD50K_SOURCE, licence, role, "", attribution))
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_load(self, path: Path) -> ServiceResult[bool]:
        """Read a manifest JSON file; an error leaves the current entries untouched."""
        try:
            raw = json.loads(Path(path).read_text(encoding="utf-8"))
            rows = raw.get(K.MANIFEST_KEY) if isinstance(raw, dict) else None
            if not isinstance(rows, list):
                missing = "Manifest needs an 'entries' list"
                return ServiceResult.s_Err(missing, StatusCode.ERROR, False)
            parsed = [ManifestEntry.s_FromDict(row) for row in rows]
            self.__m_entries = parsed
            return ServiceResult.s_Ok(True, f"{len(parsed)} entries")
        except Exception as exc:
            AppLog.s_Failed(exc)
            return ServiceResult.s_Err(f"Manifest load failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_save(self, path: Path) -> bool:
        """Write the manifest JSON file."""
        try:
            body = {K.MANIFEST_KEY: [e.m_to_dict() for e in self.__m_entries]}
            Path(path).write_text(json.dumps(body, indent=2), encoding="utf-8")
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_iter_shippable(self) -> list[ManifestEntry]:
        """Entries allowed in release weights (CC0 / CC-BY only)."""
        try:
            return [e for e in self.__m_entries if e.m_is_shippable()]
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass

    def m_iter_all(self) -> list[ManifestEntry]:
        """Every entry including evaluation-only (NC / NC-SA) sources."""
        try:
            return list(self.__m_entries)
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass

    def m_write_attribution(self, path: Path) -> bool:
        """Write ATTRIBUTION.md: each shippable source, licence, clip count and every credit."""
        try:
            counts: dict[tuple[str, str], int] = {}
            authors: dict[tuple[str, str], set[str]] = {}
            for entry in self.m_iter_shippable():
                key = (entry.m_source, entry.m_licence)
                counts[key] = counts.get(key, 0) + 1
                if entry.m_attribution:  # CC-BY asks for every author, not one per source
                    authors.setdefault(key, set()).add(entry.m_attribution)
            lines = [K.ATTRIBUTION_TITLE, ""]
            for (source, licence), count in sorted(counts.items()):
                lines.append(f"- {source}: {count} clips, licence {licence}")
                lines.extend(f"  - {text}" for text in sorted(authors.get((source, licence), ())))
            Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
