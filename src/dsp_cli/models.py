"""Data carriers for the offline node CLI runner."""

from pathlib import Path

import numpy as np

from src.dsp_cli.constants import BitDepth


class CliRequest:
    """Parsed, validated description of one offline run."""

    def __init__(
        self,
        input_path: Path,
        output_path: Path,
        params_path: Path | None,
        reference_path: Path | None,
        block: int,
        bit_depth: BitDepth,
        report_path: Path | None,
        overwrite: bool,
    ) -> None:
        self.input_path: Path = input_path
        self.output_path: Path = output_path
        self.params_path: Path | None = params_path
        self.reference_path: Path | None = reference_path
        self.block: int = block
        self.bit_depth: BitDepth = bit_depth
        self.report_path: Path | None = report_path
        self.overwrite: bool = overwrite


class AudioClip:
    """Multi-channel float32 audio: one 1-D array per channel."""

    def __init__(self, sample_rate: int, channels: list) -> None:
        self.sample_rate: int = sample_rate
        self.channels: list = channels

    def get_frames(self) -> int:
        """Return samples per channel."""
        return int(self.channels[0].shape[0]) if self.channels else 0

    def get_channel_count(self) -> int:
        """Return number of channels."""
        return len(self.channels)


class NodeSettings:
    """Validated settings for one node: enabled flag, mode string, and parameter map."""

    def __init__(self, enabled: bool, mode: str | None, params: dict) -> None:
        self.enabled: bool = enabled
        self.mode: str | None = mode
        self.params: dict = params


class RenderResult:
    """Output clip plus per-channel final telemetry and warnings from one render."""

    def __init__(self, clip: AudioClip, telemetry: list, warnings: list) -> None:
        self.clip: AudioClip = clip
        self.telemetry: list = telemetry
        self.warnings: list = warnings


class LevelSummary:
    """Peak and RMS in dBFS for one clip."""

    def __init__(self, peak_dbfs: float, rms_dbfs: float) -> None:
        self.peak_dbfs: float = peak_dbfs
        self.rms_dbfs: float = rms_dbfs

    def to_dict(self) -> dict:
        """Serialize for the JSON report."""
        return {"peak_dbfs": self.peak_dbfs, "rms_dbfs": self.rms_dbfs}


class SampleArrayFactory:
    """Creates contiguous float32 arrays for clips."""

    @classmethod
    def zeros(cls, length: int) -> np.ndarray:
        """Return a zeroed float32 vector."""
        return np.zeros(length, dtype=np.float32)
