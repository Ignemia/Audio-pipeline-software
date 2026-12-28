"""The run scripts and the Docker files use the app's default HTTP port."""

import re
from pathlib import Path

from src.api.http_server_constants import HttpServerConstants

ROOT = Path(__file__).resolve().parents[2]

# Each file's own statement of the port, outside the Python code.
PORT_PATTERNS = (
    ("run.ps1", r"(?m)^\$DefaultPort = (\d+)$"),
    ("run.sh", r"(?m)^DEFAULT_PORT=(\d+)$"),
    ("Dockerfile", r"(?m)^ENV SIMPLY_VOICE_CONTAINER_PORT=(\d+)$"),
    ("docker-compose.yml", r'SIMPLY_VOICE_HTTP_PORT[^"]*\}:(\d+)"'),
)


class TestStartScriptPorts:
    """A changed default must reach the scripts and Docker too."""

    def test_scripts_and_docker_use_the_default_port(self) -> None:
        """Every file names HttpServerConstants.DEFAULT_PORT."""
        try:
            for name, pattern in PORT_PATTERNS:
                ports = re.findall(pattern, (ROOT / name).read_text(encoding="utf-8"))
                assert ports == [str(HttpServerConstants.DEFAULT_PORT)], name
        except Exception:
            raise
        finally:
            pass
