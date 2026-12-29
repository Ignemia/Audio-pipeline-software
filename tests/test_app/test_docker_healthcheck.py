"""The container is healthy only while the app answers /api/health with 200."""

import http.server
import os
import socket
import subprocess
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CHECK_TIMEOUT_S = 60


class TestDockerHealthcheck:
    """Runs docker/healthcheck.py against a stand-in on a free port; no Docker needed."""

    @staticmethod
    def c_Check(port: int) -> int:
        """The exit code of the check for a port."""
        try:
            done = subprocess.run(
                [sys.executable, str(ROOT / "docker" / "healthcheck.py")],
                env={**os.environ, "SIMPLY_VOICE_CONTAINER_PORT": str(port)},
                timeout=CHECK_TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
            return done.returncode
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(("status", "code"), [(200, 0), (503, 1)])
    def test_the_answer_decides(self, status: int, code: int) -> None:
        """200 on /api/health is healthy, an error answer is not."""

        class Answer(http.server.BaseHTTPRequestHandler):
            """Answers /api/health with the given status and everything else with 404."""

            def do_GET(self) -> None:
                """Send the status only."""
                self.send_response(status if self.path == "/api/health" else 404)
                self.end_headers()

            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                """Stay silent."""

        server = http.server.HTTPServer(("127.0.0.1", 0), Answer)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            assert self.c_Check(server.server_port) == code
        except Exception:
            raise
        finally:
            server.shutdown()
            server.server_close()

    def test_an_app_that_no_longer_answers_is_unhealthy(self) -> None:
        """The port still takes connections, but nothing reads them."""
        try:
            with socket.create_server(("127.0.0.1", 0)) as silent:
                assert self.c_Check(silent.getsockname()[1]) == 1
        except Exception:
            raise
        finally:
            pass

    def test_the_image_runs_this_check(self) -> None:
        """The Dockerfile copies the script and names it in HEALTHCHECK."""
        try:
            text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
            target = "/usr/local/bin/simply-voice-healthcheck.py"
            assert f"COPY docker/healthcheck.py {target}\n" in text
            assert f'CMD ["python", "{target}"]' in text
        except Exception:
            raise
        finally:
            pass
