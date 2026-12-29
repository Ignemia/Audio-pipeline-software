"""Unit tests for CliReportWriter summary line and JSON report output."""

import json
from pathlib import Path

import numpy as np

from src.dsp_cli import (
    AudioClip,
    CliConstants,
    CliReportWriter,
    LevelSummary,
    NodeSettings,
    RenderResult,
)
from src.dsp_core import NodeConfigMode
from tests.support import SampleAudio, SampleAudioConstants
from tests.support.cli_unit_constants import CliUnitConstants


class TestReportWriter:
    """Summary line and JSON report."""

    def __m_result(self) -> tuple[AudioClip, RenderResult]:
        """Build synthetic clip and RenderResult fixture."""
        try:
            clip = AudioClip(
                SampleAudioConstants.RATE,
                [SampleAudio.s_Seconds(CliUnitConstants.SECONDS)],
            )
            return clip, RenderResult(clip, [{"node_id": "probe"}], ["a warning"])
        except Exception:
            raise
        finally:
            pass

    def test_measure_and_summary(self, tmp_path: Path) -> None:
        """Verify level measurement and human-readable summary line formatting."""
        try:
            clip, result = self.__m_result()
            level = CliReportWriter.s_Measure(clip)
            assert (
                isinstance(level, LevelSummary)
                and level.m_peak_dbfs <= 0.0
                and level.m_rms_dbfs <= level.m_peak_dbfs
            )
            line = CliReportWriter.s_Summarize("gate", clip, result, tmp_path / "out.wav")
            assert line.startswith("gate:") and "out.wav" in line and "48000 Hz" in line
        except Exception:
            raise
        finally:
            pass

    def test_a_level_that_cannot_be_measured_is_an_error(self, tmp_path: Path) -> None:
        """The report fails and the summary falls back; neither claims silence."""
        try:
            _, result = self.__m_result()
            uneven = AudioClip(48000, [np.zeros(8), np.zeros(7)])
            settings = NodeSettings(True, None, {})
            path = tmp_path / "report.json"
            failed = CliReportWriter.s_WriteJson(path, "gate", uneven, result, settings)
            assert failed.m_is_err() and not path.exists()
            line = CliReportWriter.s_Summarize("gate", uneven, result, path)
            assert line == f"gate -> {path}"
        except Exception:
            raise
        finally:
            pass

    def test_json_report_fields_and_unwritable_path(self, tmp_path: Path) -> None:
        """Verify JSON report schema and unwritable-directory error return."""
        try:
            clip, result = self.__m_result()
            settings = NodeSettings(True, NodeConfigMode.ADVANCED, {"a": 1})
            path = tmp_path / "report.json"
            assert CliReportWriter.s_WriteJson(path, "gate", clip, result, settings).m_is_ok()
            data = json.loads(path.read_text())
            assert (
                data["node"] == "gate"
                and data["warnings"] == ["a warning"]
                and data["settings"]["mode"] == "adv"
            )
            assert {"input", "output", "telemetry", "frames", "channels"} <= set(data)
            failed = CliReportWriter.s_WriteJson(tmp_path, "gate", clip, result, settings)
            assert failed.m_is_err()
            assert failed.m_get_message().startswith(CliConstants.MSG_REPORT_WRITE)
        except Exception:
            raise
        finally:
            pass
