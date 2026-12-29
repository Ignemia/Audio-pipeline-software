"""Folder of the finished debug captures: one directory with WAV files and a manifest each."""

import json
import re
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np

from src.common import AtomicFileWriter
from src.diagnostics.debug_retention_policy import DebugRetentionPolicy
from src.diagnostics.debug_sample_manifest import DebugSampleManifest
from src.diagnostics.enums import SampleCaptureState
from src.diagnostics.runtime_log import RuntimeLog
from src.dsp_core import ServiceResult, StatusCode

WavWriter = Callable[[Path, np.ndarray, int], ServiceResult[int]]


class DebugSampleStore:
    """Names, writes, finds, lists and limits the captures; never called on the audio thread."""

    __RE_SAFE_ID: re.Pattern[str] = re.compile(r"^[A-Za-z0-9._-]+$")
    __RE_SLUG: re.Pattern[str] = re.compile(r"[^a-z0-9]+")
    MANIFEST_NAME: str = "manifest.json"
    SLUG_MAX_CHARS: int = 32
    SLUG_DEFAULT: str = "capture"

    def __init__(self, samples_dir: Path, wav_writer: WavWriter, retention_bytes: int) -> None:
        """Bind the folder, the injected WAV writer and the size the folder may have."""
        try:
            self.__m_samples_dir: Path = samples_dir
            self.__m_wav_writer: WavWriter = wav_writer
            self.__m_retention_bytes: int = retention_bytes
        except Exception as exc:
            raise RuntimeError("Failed to initialize DebugSampleStore") from exc
        finally:
            pass

    def m_make_id(self, label: str) -> str:
        """Build '<UTC yyyymmdd-HHMMSS>-<slug>' and make it unique inside the samples directory."""
        try:
            slug = self.__RE_SLUG.sub("-", label.lower()).strip("-")[: self.SLUG_MAX_CHARS]
            base = f"{RuntimeLog.s_MakeStamp()}-{slug or self.SLUG_DEFAULT}"
            candidate, counter = base, 1
            while (self.__m_samples_dir / candidate).exists():
                counter += 1
                candidate = f"{base}-{counter}"
            return candidate
        except Exception:
            return f"{RuntimeLog.s_MakeStamp()}-{self.SLUG_DEFAULT}"
        finally:
            pass

    def m_get_folder(self, capture_id: str) -> Path:
        """Return the directory of a capture."""
        try:
            return self.__m_samples_dir / capture_id
        except Exception as exc:
            raise RuntimeError(f"No folder for capture {capture_id}: {exc}") from exc
        finally:
            pass

    def m_write_tracks(
        self, manifest: DebugSampleManifest, tap_names: Sequence[str], buffers: Sequence[np.ndarray]
    ) -> ServiceResult[dict[str, int]]:
        """Write <tap>.wav for every tap that got sound; data is the frames of each file.

        An error keeps the files written before it, and its data names them.
        """
        frames_written: dict[str, int] = {}
        try:
            folder = self.m_get_folder(manifest.m_get_capture_id())
            folder.mkdir(parents=True, exist_ok=True)
            for tap, buf in zip(tap_names, buffers, strict=True):
                if buf.shape[0] == 0:
                    continue
                res = self.__m_wav_writer(folder / f"{tap}.wav", buf, manifest.m_get_sample_rate())
                if res.m_is_err():
                    return ServiceResult.s_Err(
                        f"{tap}: {res.m_get_message()}", StatusCode.ERROR, frames_written
                    )
                frames_written[tap] = res.m_get_data() or 0
            return ServiceResult.s_Ok(frames_written)
        except Exception as exc:
            raise OSError(f"cannot write the capture: {exc}") from exc
        finally:
            pass

    def m_write_manifest(
        self, manifest: DebugSampleManifest, state: SampleCaptureState, error: str
    ) -> bool:
        """Write manifest.json with the final state of the capture."""
        try:
            document = manifest.m_to_dict(state, error)
            payload = json.dumps(document, indent=2, default=str).encode("utf-8")
            folder = self.m_get_folder(manifest.m_get_capture_id())
            return AtomicFileWriter.s_Write(folder / self.MANIFEST_NAME, payload)
        except Exception as exc:
            raise OSError(f"cannot write the manifest: {exc}") from exc
        finally:
            pass

    def m_enforce_limit(self, keep_id: str) -> bool:
        """Delete the oldest captures above the size limit, never keep_id."""
        try:
            return DebugRetentionPolicy.s_Enforce(
                self.__m_samples_dir, self.__m_retention_bytes, keep_id
            ).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_IsSafeId(capture_id: str) -> bool:
        """Return True for an id that cannot lead out of the folder."""
        try:
            is_dots = not capture_id.strip(".")  # "." and ".." name folders
            return not is_dots and DebugSampleStore.__RE_SAFE_ID.match(capture_id) is not None
        except Exception:
            return False
        finally:
            pass

    def m_find(self, capture_id: str) -> ServiceResult[DebugSampleManifest]:
        """Return the manifest of a stored capture."""
        try:
            if not self.s_IsSafeId(capture_id):
                return ServiceResult.s_Err("Invalid capture id", code=StatusCode.INVALID_PARAMETER)
            path = self.m_get_folder(capture_id) / self.MANIFEST_NAME
            if not path.is_file():
                return ServiceResult.s_Err("Capture not found", code=StatusCode.NOT_FOUND)
            return DebugSampleManifest.s_FromDict(json.loads(path.read_text(encoding="utf-8")))
        except Exception as exc:
            return ServiceResult.s_Err(f"Capture lookup failed: {exc}")
        finally:
            pass

    def m_list(self) -> dict[str, DebugSampleManifest]:
        """Return the readable captures by id."""
        try:
            if not self.__m_samples_dir.is_dir():
                return {}
            found: dict[str, DebugSampleManifest] = {}
            for folder in self.__m_samples_dir.iterdir():
                manifest = self.m_find(folder.name).m_get_data()
                if manifest is not None:
                    found[folder.name] = manifest
            return found
        except Exception:
            return {}
        finally:
            pass
