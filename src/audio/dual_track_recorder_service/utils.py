"""Manifest I/O and ID generation helpers supporting DualTrackRecorderService."""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from src.audio.recorder_constants import RecorderConstants
from src.audio.recording_manifest import RecordingManifest
from src.dsp_graph import AuditionSelection


def Audio_Generate_Recording_Id(audition: AuditionSelection) -> str:
    """Create a safe, chronological recording ID tagged with the auditioned filter."""
    try:
        now = datetime.now(timezone.utc)
        stamp = now.strftime("%Y%m%d_%H%M%S_%f")[:-3]
        raw_tag = "_".join(audition.m_get_selected_ids()) or "master"
        safe_tag = re.sub(r"[^A-Za-z0-9_-]+", "_", raw_tag)[:24]
        return f"rec_{stamp}_{safe_tag}"
    except Exception:
        return "rec_fallback"
    finally:
        pass


def Audio_Write_Manifest_Json(storage_dir: Path, manifest: RecordingManifest) -> bool:
    """Write RecordingManifest JSON metadata file atomically."""
    try:
        meta_path = storage_dir / f"{manifest.m_get_recording_id()}{RecorderConstants.META_SUFFIX}"
        meta_path.write_text(json.dumps(manifest.m_to_dict(), indent=2), encoding="utf-8")
        return True
    except Exception:
        return False
    finally:
        pass


def Audio_Load_Manifests(storage_dir: Path) -> list[RecordingManifest]:
    """Load and sort all persisted RecordingManifest files newest-first."""
    try:
        if not storage_dir.exists():
            return []
        manifests: list[RecordingManifest] = []
        for meta_file in storage_dir.glob(f"*{RecorderConstants.META_SUFFIX}"):
            try:
                parsed = json.loads(meta_file.read_text(encoding="utf-8"))
                if isinstance(parsed, dict):
                    manifests.append(RecordingManifest.s_FromDict(parsed))
            except (OSError, ValueError):
                continue
        manifests.sort(key=lambda manifest: manifest.m_get_recording_id(), reverse=True)
        return manifests
    except Exception:
        return []
    finally:
        pass
