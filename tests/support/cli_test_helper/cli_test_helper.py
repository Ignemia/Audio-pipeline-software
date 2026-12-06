"""Temporary WAV builder and subprocess entry runner for CLI integration tests."""

import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from tests.support.cli_test_constants import CliTestConstants


class CliTestHelper:
    """Builds temporary WAV files and runs entry points."""

    @staticmethod
    def s_WriteWav(
        path: Path, data: np.ndarray, rate: int = CliTestConstants.RATE
    ) -> Path:
        """Write float32 WAV file at rate and return path."""
        try:
            wavfile.write(str(path), rate, data.astype(np.float32))
            return path
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_RunEntry(
        package: str, args: list[str], cwd: Path
    ) -> subprocess.CompletedProcess[str]:
        """Run node package CLI entry point subprocess from cwd."""
        try:
            script = CliTestConstants.ROOT / "src" / "dsp_nodes" / package / "__init__.py"
            return subprocess.run(
                [sys.executable, str(script), *args],
                cwd=str(cwd),
                capture_output=True,
                text=True,
                timeout=CliTestConstants.SUBPROCESS_TIMEOUT_S,
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Rms(x: np.ndarray) -> float:
        """Compute float64 RMS amplitude of ndarray."""
        try:
            return float(np.sqrt(np.mean(np.square(x.astype(np.float64)))))
        except Exception:
            raise
        finally:
            pass
