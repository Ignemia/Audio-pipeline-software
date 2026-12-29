"""Tests for node CLI settings shapes, validation errors, and exit codes."""

import json
from pathlib import Path

import pytest

from src.dsp_cli import (
    CliArgumentParser,
    CliConstants,
    CliExitCode,
    NodeCliRunner,
    NodeSettingsLoader,
)
from src.dsp_core import NodeConfigMode, SettingsVersionConstants
from src.dsp_nodes.eq import EqNode, EqParamKeys
from src.dsp_nodes.gate import GateParamKeys, NoiseGateNode
from tests.golden import GoldenSignalFactory
from tests.support.cli_test_helper import CliTestHelper


class TestSettingsAndArguments:
    """Settings shapes, rejection paths, and exit codes."""

    def test_all_three_settings_shapes(self, tmp_path: Path) -> None:
        """Verify flat, nested, and app-level settings JSON shapes all load cleanly."""
        try:
            flat = tmp_path / "flat.json"
            flat.write_text(json.dumps({"mode": "adv", "thresh": -40.0}))
            nested = tmp_path / "nested.json"
            nested.write_text(
                json.dumps({"enabled": True, "mode": "adv", "params": {"thresh": -40.0}})
            )
            app = tmp_path / "app.json"
            app.write_text(
                json.dumps(
                    {
                        "schema_version": SettingsVersionConstants.CURRENT_SCHEMA_VERSION,
                        "nodes": {"gate": {"mode": "adv", "params": {"thresh": -40.0}}},
                    }
                )
            )
            for path in (flat, nested, app):
                res = NodeSettingsLoader.s_Load(path, "gate")
                assert res.m_is_ok()
                settings = res.m_get_data()
                assert settings is not None
                assert settings.m_mode == NodeConfigMode.ADVANCED
                assert settings.m_params == {"thresh": -40.0}
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("version", [10, "11"])
    def test_an_older_app_file_is_refused(self, tmp_path: Path, version: object) -> None:
        """Its numbers may mean something else now, so it is not rendered with them."""
        try:
            old = tmp_path / "settings.json"
            old.write_text(
                json.dumps({"schema_version": version, "nodes": {"aec": {"params": {}}}})
            )
            res = NodeSettingsLoader.s_Load(old, "aec")
            assert res.m_is_err()
            assert res.m_get_message() == CliConstants.MSG_SETTINGS_OLD_VERSION
        except Exception:
            raise
        finally:
            pass

    def test_unknown_parameter_exits_settings(self, tmp_path: Path) -> None:
        """Verify unknown parameter key exits with CliExitCode.SETTINGS."""
        try:
            in_wav = CliTestHelper.s_WriteWav(
                tmp_path / "in.wav", GoldenSignalFactory.s_VocalLike(4096)
            )
            bad = tmp_path / "bad.json"
            bad.write_text(json.dumps({"definitelyNotAParam": 1.0}))
            code = NodeCliRunner.s_Run(
                NoiseGateNode,
                ["-i", str(in_wav), "-o", str(tmp_path / "o.wav"), "-p", str(bad)],
                GateParamKeys,
            )
            assert code == CliExitCode.SETTINGS.value
        except Exception:
            raise
        finally:
            pass

    def test_missing_input_and_existing_output_exit_usage(self, tmp_path: Path) -> None:
        """Verify missing input and un-overwritten existing output exit with USAGE."""
        try:
            code = NodeCliRunner.s_Run(
                NoiseGateNode,
                ["-i", str(tmp_path / "nope.wav"), "-o", str(tmp_path / "o.wav")],
                GateParamKeys,
            )
            assert code == CliExitCode.USAGE.value
            in_wav = CliTestHelper.s_WriteWav(
                tmp_path / "in.wav", GoldenSignalFactory.s_VocalLike(4096)
            )
            existing = CliTestHelper.s_WriteWav(
                tmp_path / "exists.wav", GoldenSignalFactory.s_VocalLike(4096)
            )
            assert (
                NodeCliRunner.s_Run(
                    NoiseGateNode, ["-i", str(in_wav), "-o", str(existing)], GateParamKeys
                )
                == CliExitCode.USAGE.value
            )
            assert (
                NodeCliRunner.s_Run(
                    NoiseGateNode,
                    ["-i", str(in_wav), "-o", str(existing), "--overwrite"],
                    GateParamKeys,
                )
                == CliExitCode.OK.value
            )
        except Exception:
            raise
        finally:
            pass

    def test_bad_block_and_bit_depth(self, tmp_path: Path) -> None:
        """Verify invalid block sizes and unsupported bit-depth values fail parsing."""
        try:
            in_wav = CliTestHelper.s_WriteWav(
                tmp_path / "in.wav", GoldenSignalFactory.s_VocalLike(4096)
            )
            res = CliArgumentParser.s_Parse(
                "gate", ["-i", str(in_wav), "-o", str(tmp_path / "o.wav"), "--block", "1"]
            )
            assert res.m_is_err()
            res = CliArgumentParser.s_Parse(
                "gate", ["-i", str(in_wav), "-o", str(tmp_path / "o.wav"), "--bit-depth", "8"]
            )
            assert res.m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_unsupported_sample_rate_exits_audio_io(self, tmp_path: Path) -> None:
        """Verify unsupported input sample rate exits with CliExitCode.AUDIO_IO."""
        try:
            in_wav = CliTestHelper.s_WriteWav(
                tmp_path / "in.wav", GoldenSignalFactory.s_VocalLike(4096), rate=4000
            )
            code = NodeCliRunner.s_Run(
                NoiseGateNode, ["-i", str(in_wav), "-o", str(tmp_path / "o.wav")], GateParamKeys
            )
            assert code == CliExitCode.AUDIO_IO.value
        except Exception:
            raise
        finally:
            pass

    def test_settings_that_disagree_with_each_other_are_refused(self, tmp_path: Path) -> None:
        """Seven bands without their slope lists fail loudly instead of writing dry audio."""
        try:
            in_wav = CliTestHelper.s_WriteWav(
                tmp_path / "in.wav", GoldenSignalFactory.s_VocalLike(4096)
            )
            params: dict[str, object] = {
                "bandCount": 7,
                "frequencies": [60, 150, 400, 1000, 2400, 6000, 15000],
                "gains": [0, 0, 0, 12, 0, 0, 0],
            }
            arguments = ["-i", str(in_wav), "-o", str(tmp_path / "o.wav")]
            arguments += ["-p", str(tmp_path / "eq.json")]
            (tmp_path / "eq.json").write_text(json.dumps(params))
            code = NodeCliRunner.s_Run(EqNode, arguments, EqParamKeys)
            assert code == CliExitCode.SETTINGS.value
            assert not (tmp_path / "o.wav").exists()
            params.update(slopes=[0] * 7, slopeManual=[0] * 7)
            (tmp_path / "eq.json").write_text(json.dumps(params))
            assert NodeCliRunner.s_Run(EqNode, arguments, EqParamKeys) == CliExitCode.OK.value
        except Exception:
            raise
        finally:
            pass
