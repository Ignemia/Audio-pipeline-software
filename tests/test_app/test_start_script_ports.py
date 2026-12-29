"""The run scripts, the Docker files and the dev server use the app's default HTTP port."""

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
    ("setup_parts/setup_docker.sh", r'(?m)^DOCKER_PORT=.*RESONANT_HTTP_PORT:-(\d+)\}\}"'),
    ("setup_parts/setup_paths.ps1", r"(?m)^\$DockerPort = .*RESONANT_HTTP_PORT, (\d+)\)"),
    ("frontend/webapp/vite.config.ts", r"(?m)^const APP_ADDRESS = 'http://127\.0\.0\.1:(\d+)';$"),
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

    def test_setup_asks_for_the_node_version_of_the_package_file(self) -> None:
        """Setup looks for Node.js before Python can read that file."""
        try:
            package = (ROOT / "frontend/webapp/package.json").read_text(encoding="utf-8")
            needed = re.findall(r'"node": ">=(\d+\.\d+)', package)
            assert len(needed) == 1
            for name, pattern in (
                ("setup_paths.ps1", r"(?m)^\$NodeMinimum = '([\d.]+)'"),
                ("setup_paths.sh", r'(?m)^NODE_MINIMUM="([\d.]+)"'),
            ):
                script = (ROOT / "setup_parts" / name).read_text(encoding="utf-8")
                assert re.findall(pattern, script) == needed, name
        except Exception:
            raise
        finally:
            pass
