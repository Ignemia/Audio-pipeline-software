"""Tests for node package CLI entry points and clean import graph boundaries."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

from src.dsp_cli import CliExitCode
from tests.golden import GoldenSignalFactory
from tests.support.cli_test_constants import CliTestConstants
from tests.support.cli_test_helper import CliTestHelper


class TestEntryPoints:
    """Every node package runs as a script from an unrelated working directory."""

    def test_the_node_packages_are_found(self) -> None:
        """The cases below come from the sources; an empty list would run none of them."""
        try:
            assert {"eq", "denoise"} <= set(CliTestConstants.NODE_PACKAGES)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "package",
        [p for p in CliTestConstants.NODE_PACKAGES if p not in CliTestConstants.NOT_RENDERED],
    )
    def test_entry_point_subprocess_all_nodes(self, tmp_path: Path, package: str) -> None:
        """Verify the node package __init__.py runs standalone on temporary WAV."""
        try:
            src_wav = CliTestHelper.s_WriteWav(
                tmp_path / "in.wav", GoldenSignalFactory.s_VocalLike(CliTestConstants.SAMPLES)
            )
            out = tmp_path / "out.wav"
            proc = CliTestHelper.s_RunEntry(
                package, ["-i", str(src_wav), "-o", str(out)], tmp_path
            )
            assert proc.returncode == CliExitCode.OK.value, proc.stderr
            rate, data = wavfile.read(str(out))
            assert rate == CliTestConstants.RATE
            assert data.shape[0] == CliTestConstants.SAMPLES
            assert np.isfinite(data).all()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("package", CliTestConstants.NODE_PACKAGES)
    def test_help_exits_zero(self, tmp_path: Path, package: str) -> None:
        """Verify node CLI --help exits with zero status."""
        try:
            proc = CliTestHelper.s_RunEntry(package, ["--help"], tmp_path)
            assert proc.returncode == CliExitCode.OK.value
            assert "--input" in proc.stdout
            assert proc.stdout.count("usage:") == 1
        except Exception:
            raise
        finally:
            pass

    def test_runner_import_graph_has_no_device_or_api(self) -> None:
        """Verify importing src.dsp_cli never pulls in sounddevice or src.api."""
        try:
            code = (
                "import sys, src.dsp_cli; "
                "bad=[m for m in sys.modules if m=='sounddevice' or m.startswith('src.api')]; "
                "sys.exit(1 if bad else 0)"
            )
            proc = subprocess.run(
                [sys.executable, "-c", code],
                cwd=str(CliTestConstants.ROOT),
                capture_output=True,
                text=True,
            )
            assert proc.returncode == 0, proc.stderr
        except Exception:
            raise
        finally:
            pass
