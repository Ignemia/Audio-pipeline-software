"""Console summary and optional JSON report for an offline node run."""

import json
from pathlib import Path

import numpy as np

from src.dsp_cli.constants import CliConstants
from src.dsp_cli.models import AudioClip, LevelSummary, NodeSettings, RenderResult
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import DspUnitConverter, LevelMeter


class CliReportWriter:
    """Formats levels and telemetry for humans and for the JSON report."""

    @classmethod
    def measure(cls, clip: AudioClip) -> LevelSummary:
        """Peak and RMS across all channels in dBFS."""
        stacked = np.stack(clip.channels, axis=0).astype(np.float64)
        peak = float(np.max(np.abs(stacked))) if stacked.size else 0.0
        rms = LevelMeter.s_Rms(stacked, dtype=np.float64) if stacked.size else 0.0
        return LevelSummary(DspUnitConverter.s_LinearToDb(peak), DspUnitConverter.s_LinearToDb(rms))

    @classmethod
    def summarize(
        cls, node_id: str, source: AudioClip, result: RenderResult, out_path: Path
    ) -> str:
        """One-line human summary."""
        lv_in = cls.measure(source)
        lv_out = cls.measure(result.clip)
        return CliConstants.SUMMARY_TEMPLATE.format(
            node=node_id,
            frames=source.get_frames(),
            channels=source.get_channel_count(),
            rate=source.sample_rate,
            in_peak=lv_in.peak_dbfs,
            in_rms=lv_in.rms_dbfs,
            out_peak=lv_out.peak_dbfs,
            out_rms=lv_out.rms_dbfs,
            path=out_path,
        )

    @classmethod
    def write_json(
        cls,
        path: Path,
        node_id: str,
        source: AudioClip,
        result: RenderResult,
        settings: NodeSettings,
    ) -> ServiceResult:
        """Write the JSON report."""
        payload = {
            "node": node_id,
            "sample_rate": source.sample_rate,
            "frames": source.get_frames(),
            "channels": source.get_channel_count(),
            "input": cls.measure(source).to_dict(),
            "output": cls.measure(result.clip).to_dict(),
            "settings": {
                "enabled": settings.enabled,
                "mode": settings.mode,
                "params": settings.params,
            },
            "telemetry": result.telemetry,
            "warnings": result.warnings,
        }
        try:
            path.write_text(
                json.dumps(payload, indent=CliConstants.JSON_INDENT, default=str),
                encoding=CliConstants.ENCODING,
            )
        except OSError as exc:
            return ServiceResult.s_Err(
                f"{CliConstants.MSG_WAV_WRITE}: {path} ({exc})", code=StatusCode.ERROR
            )
        return ServiceResult.s_Ok(True)
