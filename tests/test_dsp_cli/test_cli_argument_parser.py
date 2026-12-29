"""Unit tests for CliArgumentParser internals and validation errors."""

from pathlib import Path

import pytest

from src.dsp_cli import BitDepth, CliArgumentParser
from tests.support import SampleAudio


class TestArgumentParserInternals:
    """Parsing never ends the process."""

    def test_help_and_errors_return_instead_of_exiting(
        self, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Verify --help and a missing flag come back as results; argparse prints both."""
        try:
            helped = CliArgumentParser.s_Parse("gate", ["--help"])
            assert helped.m_is_ok() and helped.m_get_data() is None
            assert capsys.readouterr().out.count("usage:") == 1
            assert CliArgumentParser.s_Parse("gate", []).m_is_err()
            printed = capsys.readouterr().err
            assert "usage:" in printed and "--input" in printed
        except Exception:
            raise
        finally:
            pass

    def test_validation_errors(self, tmp_path: Path) -> None:
        """Verify missing parent directory, missing reference file, and valid --bit-depth."""
        try:
            wav = SampleAudio.s_WriteWav(tmp_path / "in.wav", SampleAudio.s_Seconds(0.1))
            missing_dir = tmp_path / "nope" / "out.wav"
            assert CliArgumentParser.s_Parse(
                "gate", ["-i", str(wav), "-o", str(missing_dir)]
            ).m_is_err()
            assert CliArgumentParser.s_Parse(
                "gate",
                [
                    "-i",
                    str(wav),
                    "-o",
                    str(tmp_path / "o.wav"),
                    "-r",
                    str(tmp_path / "ghost.wav"),
                ],
            ).m_is_err()
            ok = CliArgumentParser.s_Parse(
                "gate", ["-i", str(wav), "-o", str(tmp_path / "o.wav"), "--bit-depth", "24"]
            )
            ok_data = ok.m_get_data()
            assert ok_data is not None
            assert ok_data.m_bit_depth == BitDepth.PCM24
        except Exception:
            raise
        finally:
            pass

    def test_report_path_is_checked_before_the_render(self, tmp_path: Path) -> None:
        """A report never replaces a file of the run, or an old one without --overwrite."""
        try:
            wav = SampleAudio.s_WriteWav(tmp_path / "in.wav", SampleAudio.s_Seconds(0.1))
            old = tmp_path / "old.json"
            old.write_text("{}")
            base = ["-i", str(wav), "-o", str(tmp_path / "out.wav"), "--report"]
            for refused in (wav, tmp_path / "out.wav", old, tmp_path / "nope" / "r.json"):
                assert CliArgumentParser.s_Parse("gate", [*base, str(refused)]).m_is_err()
            assert CliArgumentParser.s_Parse("gate", [*base, str(old), "--overwrite"]).m_is_ok()
            assert CliArgumentParser.s_Parse(
                "gate", [*base, str(wav), "--overwrite"]
            ).m_is_err()
            assert CliArgumentParser.s_Parse("gate", [*base, str(tmp_path / "r.json")]).m_is_ok()
        except Exception:
            raise
        finally:
            pass
