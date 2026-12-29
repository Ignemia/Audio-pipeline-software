"""Unit tests for NodeCliRunner failure exit code mappings."""

import io
import json
import sys
from pathlib import Path

import numpy as np
import pytest

from src.dsp_cli import CliConstants, CliExitCode, NodeCliRunner
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from tests.support import SampleAudio
from tests.support.nan_node import NanNode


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

    @staticmethod
    def c_Garbage(tmp_path: Path) -> str:
        """Return the path of a file that is no WAV file."""
        try:
            path = tmp_path / "garbage.wav"
            path.write_bytes(b"xx")
            return str(path)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("text", ["{", json.dumps({GateParamKeys.THRESH: 999.0})])
    def test_a_settings_file_that_cannot_be_used(self, tmp_path: Path, text: str) -> None:
        """Broken JSON and a value outside its range: exit 3, and no output file."""
        try:
            settings = tmp_path / "settings.json"
            settings.write_text(text, encoding="utf-8")
            args = self.__m_args(tmp_path, ["-p", str(settings)])
            code = NodeCliRunner.s_Run(NoiseGateNode, args, GateParamKeys)
            assert code == CliExitCode.SETTINGS
            assert not (tmp_path / "out.wav").exists()
        except Exception:
            raise
        finally:
            pass

    def test_an_input_that_is_no_sound(self, tmp_path: Path) -> None:
        """Exit 4, and no output file."""
        try:
            args = ["-i", self.c_Garbage(tmp_path), "-o", str(tmp_path / "out.wav")]
            code = NodeCliRunner.s_Run(NoiseGateNode, args, GateParamKeys)
            assert code == CliExitCode.AUDIO_IO
            assert not (tmp_path / "out.wav").exists()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("is_sound", [False, True])
    def test_the_speaker_reference(self, tmp_path: Path, is_sound: bool) -> None:
        """A reference that is no sound is exit 4; with a good one the same run succeeds."""
        try:
            reference = self.c_Garbage(tmp_path)
            if is_sound:
                SampleAudio.s_WriteWav(Path(reference), SampleAudio.s_Seconds(0.2))
            args = self.__m_args(tmp_path, ["-r", reference])
            code = NodeCliRunner.s_Run(EchoCancellationNode, args, AecParamKeys)
            assert code == (CliExitCode.OK if is_sound else CliExitCode.AUDIO_IO)
            assert (tmp_path / "out.wav").exists() is is_sound
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("option", ["-o", "--report"])
    def test_a_folder_in_the_place_of_a_result(
        self, tmp_path: Path, option: str, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The sound and the report are files: exit 4 with a reason, and the folder stays."""
        try:
            folder = tmp_path / "folder"
            folder.mkdir()
            args = self.__m_args(tmp_path, [option, str(folder), "--overwrite"])
            code = NodeCliRunner.s_Run(NoiseGateNode, args, GateParamKeys)
            assert code == CliExitCode.AUDIO_IO
            assert CliConstants.ERROR_PREFIX in capsys.readouterr().err
            assert folder.is_dir() and list(folder.iterdir()) == []
        except Exception:
            raise
        finally:
            pass

    def test_a_node_that_gives_no_numbers_is_a_processing_error(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """NaN would be written as noise or silence: exit 5 and no file instead."""
        try:
            code = NodeCliRunner.s_Run(NanNode, self.__m_args(tmp_path, []), GateParamKeys)
            assert code == CliExitCode.PROCESSING
            assert CliConstants.MSG_NON_FINITE in capsys.readouterr().err
            assert not (tmp_path / "out.wav").exists()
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
    @pytest.mark.parametrize("is_every_block", [True, False], ids=["every_block", "one_block"])
    def test_node_that_crashes_is_a_processing_error(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        is_every_block: bool,
    ) -> None:
        """A node whose blocks come back dry after an exception writes no file and exits 5."""
        try:
            process = NoiseGateNode.m_process_core
            calls: list[int] = []

            def crash(node: NoiseGateNode, samples: np.ndarray) -> np.ndarray:
                """Fail in every block, or only in the third."""
                calls.append(1)
                if is_every_block or len(calls) == 3:
                    raise ValueError("boom")
                return process(node, samples)

            monkeypatch.setattr(NoiseGateNode, "m_process_core", crash)
            code = NodeCliRunner.s_Run(NoiseGateNode, self.__m_args(tmp_path, []), GateParamKeys)
            assert code == CliExitCode.PROCESSING
            error = capsys.readouterr().err
            assert CliConstants.MSG_NODE_FAILED in error and "boom" in error
            assert is_every_block or "1 blocks" in error
            assert len(calls) > 3 or is_every_block
            assert not (tmp_path / "out.wav").exists()
        except Exception:
            raise
        finally:
            pass
