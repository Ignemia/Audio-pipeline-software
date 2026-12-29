"""The start scripts ask the server on this computer without the proxy of the network."""

import functools
import http.server
import os
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class TestRunProxy:
    """A company network sets http_proxy and often no no_proxy."""

    def test_the_probe_does_not_ask_through_a_proxy(self, tmp_path: Path) -> None:
        """The stand-in of curl and wget reaches the app although the proxy answers nothing."""
        try:
            (tmp_path / "health").write_text("{}", encoding="utf-8")
            serve = functools.partial(http.server.SimpleHTTPRequestHandler, directory=tmp_path)
            server = http.server.HTTPServer(("127.0.0.1", 0), serve)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                env = {
                    name: value
                    for name, value in os.environ.items()
                    if not name.lower().endswith("_proxy")
                }
                env["http_proxy"] = "http://127.0.0.1:9"  # nothing listens there
                url = f"http://127.0.0.1:{server.server_address[1]}/health"
                ran = subprocess.run(
                    [sys.executable, str(ROOT / "tools/run_probe/__init__.py"), "get", url, "5"],
                    capture_output=True,
                    text=True,
                    env=env,
                    check=False,
                )
                assert (ran.returncode, ran.stdout) == (0, "{}"), ran.stderr
            finally:
                server.shutdown()
                server.server_close()
        except Exception:
            raise
        finally:
            pass

    def test_run_sh_asks_curl_and_wget_without_a_proxy(self) -> None:
        """Both are told so; the health check of a start would otherwise never succeed."""
        try:
            script = (ROOT / "run.sh").read_text(encoding="utf-8")
            body = script.split("http_get() {", 1)[1].split("\n}", 1)[0]
            assert "curl --noproxy '*' " in body
            assert "http_proxy= wget " in body
        except Exception:
            raise
        finally:
            pass
