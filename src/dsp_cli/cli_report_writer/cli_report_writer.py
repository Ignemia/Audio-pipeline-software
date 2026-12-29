"""Console summary and optional JSON report for an offline node run."""

import json
from pathlib import Path

import numpy as np

from src.dsp_cli.audio_clip import AudioClip
from src.dsp_cli.cli_constants import CliConstants
from src.dsp_cli.cli_report_keys import CliReportKeys
from src.dsp_cli.level_summary import LevelSummary
from src.dsp_cli.node_settings import NodeSettings
from src.dsp_cli.render_result import RenderResult
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_math import DspUnitConverter, LevelMeter


class CliReportWriter:
    """Formats levels and telemetry for humans and for the JSON report."""

    @staticmethod
    def s_Measure(clip: AudioClip) -> LevelSummary:
        """Peak and RMS across all channels in dBFS."""
        try:
            stacked = np.stack(clip.m_channels, axis=0).astype(np.float64)
            peak = float(np.max(np.abs(stacked))) if stacked.size else 0.0
            rms = LevelMeter.s_Rms(stacked, dtype=np.float64) if stacked.size else 0.0
            return LevelSummary(
                DspUnitConverter.s_LinearToDb(peak),
                DspUnitConverter.s_LinearToDb(rms),
            )
        except Exception:
            return LevelSummary(
                DspBaseConstants.SILENCE_DBFS, DspBaseConstants.SILENCE_DBFS
            )
        finally:
            pass

    @staticmethod
    def s_Summarize(
        node_id: str,
        source: AudioClip,
        result: RenderResult,
        out_path: Path,
    ) -> str:
        """One-line human summary."""
        try:
            lv_in = CliReportWriter.s_Measure(source)
            lv_out = CliReportWriter.s_Measure(result.m_clip)
            return CliConstants.SUMMARY_TEMPLATE.format(
                node=node_id,
                frames=source.m_get_frames(),
                channels=source.m_get_channel_count(),
                rate=source.m_sample_rate,
                in_peak=lv_in.m_peak_dbfs,
                in_rms=lv_in.m_rms_dbfs,
                out_peak=lv_out.m_peak_dbfs,
                out_rms=lv_out.m_rms_dbfs,
                path=out_path,
            )
        except Exception:
            return f"{node_id} -> {out_path}"
        finally:
            pass

    @staticmethod
    def s_WriteJson(
        path: Path,
        node_id: str,
        source: AudioClip,
        result: RenderResult,
        settings: NodeSettings,
    ) -> ServiceResult[bool]:
        """Write the JSON report."""
        try:
            payload = {
                CliReportKeys.NODE: node_id,
                CliReportKeys.SAMPLE_RATE: source.m_sample_rate,
                CliReportKeys.FRAMES: source.m_get_frames(),
                CliReportKeys.CHANNELS: source.m_get_channel_count(),
                CliReportKeys.INPUT: CliReportWriter.s_Measure(source).m_to_dict(),
                CliReportKeys.OUTPUT: CliReportWriter.s_Measure(result.m_clip).m_to_dict(),
                CliReportKeys.SETTINGS: {
                    CliReportKeys.ENABLED: settings.m_enabled,
                    CliReportKeys.MODE: None if settings.m_mode is None else settings.m_mode.value,
                    CliReportKeys.PARAMS: settings.m_params,
                },
                CliReportKeys.TELEMETRY: result.m_telemetry,
                CliReportKeys.WARNINGS: result.m_warnings,
            }
            try:
                path.write_text(
                    json.dumps(payload, indent=CliConstants.JSON_INDENT, default=str),
                    encoding=CliConstants.ENCODING,
                )
            except OSError as exc:
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_REPORT_WRITE}: {path} ({exc})",
                    code=StatusCode.ERROR,
                    data=False,
                )
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR, data=False)
        finally:
            pass

