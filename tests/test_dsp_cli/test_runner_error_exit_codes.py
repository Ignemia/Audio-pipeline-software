"""Unit tests for NodeCliRunner failure exit code mappings."""

import io
import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from src.dsp_cli import CliConstants, CliExitCode, NodeCliRunner
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from tests.support import SampleAudio


class TestRunnerErrorExitCodes:
    """Every runner failure branch maps to its documented exit code."""

    def __m_args(self, tmp_path: Path, extra: list[str]) -> list[str]:
        """Build baseline valid input/output WAV CLI arguments plus extra flags."""
        try:
            wav = SampleAudio.s_WriteWav(tmp_path / "in.wav", SampleAudio.s_Seconds(0.2))
            return ["-i", str(wav), "-o", str(tmp_path / "out.wav"), *extra]
        except Exception:
            raise
        finally:
            pass

    def test_codes(self, tmp_path: Path) -> None:
        """Verify settings, audio I/O, report path, and success exit codes."""
        try:
            bad_json = tmp_path / "s.json"
            bad_json.write_text("{")
            assert (
                NodeCliRunner.s_Run(
                    NoiseGateNode, self.__m_args(tmp_path, ["-p", str(bad_json)]), GateParamKeys
                )
                == CliExitCode.SETTINGS.value
            )
            bad_value = tmp_path / "v.json"
            bad_value.write_text(json.dumps({GateParamKeys.THRESH: 999.0}))
            assert (
                NodeCliRunner.s_Run(
                    NoiseGateNode, self.__m_args(tmp_path, ["-p", str(bad_value)]), GateParamKeys
                )
                == CliExitCode.SETTINGS.value
            )
            garbage = tmp_path / "garbage.wav"
            garbage.write_bytes(b"xx")
            args = ["-i", str(garbage), "-o", str(tmp_path / "o2.wav")]
            assert (
                NodeCliRunner.s_Run(NoiseGateNode, args, GateParamKeys)
                == CliExitCode.AUDIO_IO.value
            )
            ref = SampleAudio.s_WriteWav(tmp_path / "ref.wav", SampleAudio.s_Seconds(0.2))
            bad_ref = tmp_path / "badref.wav"
            bad_ref.write_bytes(b"xx")
            assert (
                NodeCliRunner.s_Run(
                    EchoCancellationNode,
                    self.__m_args(tmp_path, ["-r", str(bad_ref), "--overwrite"]),
                    AecParamKeys,
                )
                == CliExitCode.AUDIO_IO.value
            )
            report_dir = tmp_path / "rdir"
            report_dir.mkdir()
            assert (
                NodeCliRunner.s_Run(
                    NoiseGateNode,
                    self.__m_args(tmp_path, ["--report", str(report_dir), "--overwrite"]),
                    GateParamKeys,
                )
                == CliExitCode.AUDIO_IO.value
            )
            assert (
                NodeCliRunner.s_Run(
                    EchoCancellationNode,
                    self.__m_args(tmp_path, ["-r", str(ref), "--overwrite"]),
                    AecParamKeys,
                )
                == CliExitCode.OK.value
            )
        except Exception:
            raise
        finally:
            pass

    def test_output_name_outside_the_console_code_page(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A redirected cp1252 stdout still gets the summary and the run succeeds."""
        try:
            captured = io.BytesIO()
            console = io.TextIOWrapper(captured, encoding="cp1252")
            monkeypatch.setattr(sys, "stdout", console)
            args = self.__m_args(tmp_path, [])
            args[3] = str(tmp_path / "\u0159\u97f3.wav")
            assert NodeCliRunner.s_Run(NoiseGateNode, args, GateParamKeys) == CliExitCode.OK
            console.flush()
            assert b"??.wav" in captured.getvalue()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_node_that_crashes_is_a_processing_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A node whose blocks come back dry after an exception writes no file and exits 5."""
        try:
            crash = Mock(side_effect=ValueError("boom"))
            monkeypatch.setattr(NoiseGateNode, "m_process_core", crash)
            code = NodeCliRunner.s_Run(NoiseGateNode, self.__m_args(tmp_path, []), GateParamKeys)
            assert code == CliExitCode.PROCESSING
            assert CliConstants.MSG_NODE_FAILED in capsys.readouterr().err
            assert not (tmp_path / "out.wav").exists()
        except Exception:
            raise
        finally:
            pass
