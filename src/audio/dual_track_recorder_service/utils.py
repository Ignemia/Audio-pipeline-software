"""Manifest I/O and ID generation helpers supporting DualTrackRecorderService."""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from src.audio.recorder_constants import RecorderConstants
from src.audio.recording_manifest import RecordingManifest
from src.audio.track_levels import TrackLevels
from src.common import AtomicFileWriter
from src.dsp_core import DspBaseConstants
from src.dsp_graph import AuditionSelection
from src.dsp_math import DspUnitConverter, LevelMeter


def Audio_Generate_Recording_Id(audition: AuditionSelection) -> str:
    """Create a safe, chronological recording ID tagged with the auditioned filter."""
    try:
        now = datetime.now(timezone.utc)
        cut = RecorderConstants.ID_TIME_CUT_DIGITS
        stamp = now.strftime(RecorderConstants.ID_TIME_FORMAT)[:-cut]
        raw_tag = "_".join(audition.m_get_selected_ids()) or RecorderConstants.ID_DEFAULT_TAG
        safe_tag = re.sub(RecorderConstants.UNSAFE_ID_RUN_PATTERN, "_", raw_tag)
        safe_tag = safe_tag[: RecorderConstants.ID_TAG_MAX_CHARS]
        return f"{RecorderConstants.ID_PREFIX}{stamp}_{safe_tag}"
    except Exception:
        return RecorderConstants.ID_FALLBACK
    finally:
        pass


def Audio_Measure_Levels(peak_linear: float, energy: float, frame_count: int) -> TrackLevels:
    """Turn the running peak and sum of squares of one track into its dBFS levels."""
    try:
        rms_linear = LevelMeter.s_RmsOfEnergy(energy, frame_count)
        return TrackLevels(
            DspUnitConverter.s_LinearToDb(peak_linear, DspBaseConstants.SILENCE_DBFS),
            DspUnitConverter.s_LinearToDb(rms_linear, DspBaseConstants.SILENCE_DBFS),
        )
    except Exception:
        return TrackLevels()
    finally:
        pass


def Audio_Write_Manifest_Json(storage_dir: Path, manifest: RecordingManifest) -> bool:
    """Write RecordingManifest JSON metadata file atomically."""
    try:
        meta_path = storage_dir / f"{manifest.m_get_recording_id()}{RecorderConstants.META_SUFFIX}"
        payload = json.dumps(manifest.m_to_dict(), indent=2).encode("utf-8")
        return AtomicFileWriter.s_Write(meta_path, payload)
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
