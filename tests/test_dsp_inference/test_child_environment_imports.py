"""The Inworld process has its own Python environment with NumPy but without SciPy."""

import subprocess
import sys
from pathlib import Path


class TestChildEnvironmentImports:
    """Importing src.dsp_math there would stop Inworld from starting."""

    def test_inference_library_loads_without_scipy(self) -> None:
        """None in sys.modules makes every import of the package fail."""
        try:
            root = Path(__file__).resolve().parents[2]
            code = (
                "import sys; sys.modules['scipy'] = None; import src.dsp_inference; "
                "sys.exit(1 if 'src.dsp_math' in sys.modules else 0)"
            )
            done = subprocess.run([sys.executable, "-c", code], cwd=root, timeout=60, check=False)
            assert done.returncode == 0
        except Exception:
            raise
        finally:
            pass
