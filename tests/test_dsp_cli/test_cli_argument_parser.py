"""Unit tests for CliArgumentParser internals and validation errors."""

from pathlib import Path

from src.dsp_cli import (
    ArgparseExitError,
    BitDepth,
    CliArgumentParser,
    CliExitCode,
    NonExitingArgumentParser,
)
from tests.support import SampleAudio


class TestArgumentParserInternals:
    """Non-exiting parser behaviour."""

    def test_error_and_exit_raise_instead_of_terminating(self) -> None:
        """Verify NonExitingArgumentParser raises ArgparseExitError instead of sys.exit."""
        try:
            parser = NonExitingArgumentParser(prog="p")
            parser.add_argument("--x", required=True)
            try:
                parser.parse_args([])
            except ArgparseExitError as exc:
                assert exc.m_status == CliExitCode.USAGE.value
            else:
                raise AssertionError("expected ArgparseExitError")
            assert CliArgumentParser.s_Parse("gate", ["--help"]).m_get_data() is None
            assert CliArgumentParser.s_Parse("gate", []).m_is_err()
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
