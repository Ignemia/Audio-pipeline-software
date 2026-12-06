"""Unit and integration tests for HTTP API server, static file host, and CLI argument parsing."""

import socket
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from main import CliArgumentParserService
from src.api import (
    HttpControlServerService,
    HttpServerConstants,
    HttpServerStatus,
    MimeTypeCatalog,
    StaticAssetService,
)


class TestHttpServerStatusAndMime(unittest.TestCase):
    """Test suite verifying default server statuses and MIME mappings."""

    def test_default_initial_state_is_not_initiated(self) -> None:
        """Verify that HttpControlServerService initializes in NOT_INITIATED status."""
        server = HttpControlServerService()
        self.assertEqual(server.m_get_status(), HttpServerStatus.NOT_INITIATED)
        self.assertFalse(server.m_is_running())

    def test_mime_type_resolution(self) -> None:
        """Verify authoritative MIME mappings for web assets."""
        self.assertEqual(
            MimeTypeCatalog.s_GetMimeForExtension(".html"), "text/html; charset=utf-8"
        )
        self.assertEqual(
            MimeTypeCatalog.s_GetMimeForExtension(".css"), "text/css; charset=utf-8"
        )
        self.assertEqual(
            MimeTypeCatalog.s_GetMimeForExtension(".js"), "application/javascript; charset=utf-8"
        )
        self.assertEqual(
            MimeTypeCatalog.s_GetMimeForExtension(".json"), "application/json; charset=utf-8"
        )
        self.assertEqual(MimeTypeCatalog.s_GetMimeForExtension(".svg"), "image/svg+xml")
        self.assertEqual(MimeTypeCatalog.s_GetMimeForExtension(".png"), "image/png")
        self.assertEqual(
            MimeTypeCatalog.s_GetMimeForExtension(".xyz"), "application/octet-stream"
        )


class TestStaticAssetService(unittest.TestCase):
    """Test suite verifying path resolution, asset reading, and path traversal security."""

    def setUp(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent.parent
        self.mockup_dir = repo_root / HttpServerConstants.MOCKUP_REL_DIR
        self.static_service = StaticAssetService(root_dir=self.mockup_dir)

    def test_root_resolves_to_index_html(self) -> None:
        """Verify that '/' and '' resolve to index.html in the mockup directory."""
        resolved = self.static_service.m_resolve_asset_path("/")
        self.assertIsNotNone(resolved)
        assert resolved is not None
        self.assertEqual(resolved.name, "index.html")
        self.assertTrue(self.static_service.m_asset_exists("/"))

    def test_mockup_assets_exist(self) -> None:
        """Verify that index.html, mockup.js, and style.css are resolved correctly."""
        for filename in ("index.html", "mockup.js", "style.css"):
            resolved = self.static_service.m_resolve_asset_path(filename)
            self.assertIsNotNone(resolved, f"Asset {filename} failed to resolve")
            assert resolved is not None
            self.assertTrue(resolved.is_file())
            content = self.static_service.m_read_asset_bytes(resolved)
            self.assertIsNotNone(content)
            assert content is not None
            self.assertGreater(len(content), 0)

    def test_path_traversal_attack_prevention(self) -> None:
        """Verify that directory traversal attempts outside the mockup root are rejected."""
        malicious_paths = [
            "../../pyproject.toml",
            "../mockup/../../README.md",
            "/../../../../Windows/System32/drivers/etc/hosts",
            "../",
            "..\\..\\pyproject.toml",
        ]
        for path in malicious_paths:
            self.assertIsNone(
                self.static_service.m_resolve_asset_path(path),
                f"Path traversal not blocked for: {path}",
            )


class TestCliArgumentParserService(unittest.TestCase):
    """Test suite verifying CLI argument parsing and flag aliases."""

    def test_default_cli_options(self) -> None:
        """Verify default launch options when no arguments are provided."""
        res = CliArgumentParserService.s_ParseArguments([])
        self.assertTrue(res.m_is_ok())
        options = res.m_get_data()
        assert options is not None
        self.assertTrue(options.m_is_http_enabled())
        self.assertEqual(options.m_get_http_port(), HttpServerConstants.DEFAULT_PORT)
        self.assertEqual(options.m_get_http_host(), HttpServerConstants.DEFAULT_HOST)
        self.assertFalse(options.m_is_headless())

    def test_short_form_flags(self) -> None:
        """Verify -w (http port), -hh (host), and -hl (headless) flag aliases."""
        res = CliArgumentParserService.s_ParseArguments(["-w", "9123", "-hh", "0.0.0.0", "-hl"])
        self.assertTrue(res.m_is_ok())
        options = res.m_get_data()
        assert options is not None
        self.assertEqual(options.m_get_http_port(), 9123)
        self.assertEqual(options.m_get_http_host(), "0.0.0.0")
        self.assertTrue(options.m_is_headless())

    def test_alternate_short_and_long_flags(self) -> None:
        """Verify -h (http port), --http-host, and --headless flags."""
        res = CliArgumentParserService.s_ParseArguments(
            ["-h", "8888", "--http-host", "127.0.0.2", "--headless"]
        )
        self.assertTrue(res.m_is_ok())
        options = res.m_get_data()
        assert options is not None
        self.assertEqual(options.m_get_http_port(), 8888)
        self.assertEqual(options.m_get_http_host(), "127.0.0.2")
        self.assertTrue(options.m_is_headless())

    def test_no_gui_alias(self) -> None:
        """Verify --no-gui alias."""
        res = CliArgumentParserService.s_ParseArguments(["--no-gui"])
        self.assertTrue(res.m_is_ok())
        options = res.m_get_data()
        assert options is not None
        self.assertTrue(options.m_is_headless())

    def test_help_flag_returns_clean_exit(self) -> None:
        """Verify that --help returns a successful result with None payload for clean exit."""
        res = CliArgumentParserService.s_ParseArguments(["--help"])
        self.assertTrue(res.m_is_ok())
        self.assertIsNone(res.m_get_data())
        self.assertEqual(res.m_get_message(), "Help requested and displayed")


class TestHttpControlServerLifecycle(unittest.TestCase):
    """Integration test suite verifying live HTTP server startup, delivery, and shutdown."""

    def _get_free_port(self) -> int:
        """Find an available TCP port for testing."""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]

    def test_server_live_lifecycle_and_static_serving(self) -> None:
        """Start server, fetch mockup pages over HTTP, and shut down cleanly."""
        port = self._get_free_port()
        server = HttpControlServerService(host="127.0.0.1", port=port)

        self.assertEqual(server.m_get_status(), HttpServerStatus.NOT_INITIATED)
        self.assertFalse(server.m_is_running())

        start_res = server.m_start()
        self.assertTrue(start_res.m_is_ok(), f"Server start failed: {start_res.m_get_message()}")
        self.assertEqual(server.m_get_status(), HttpServerStatus.RUNNING)
        self.assertTrue(server.m_is_running())

        base_url = server.m_get_server_url()

        req = urllib.request.Request(f"{base_url}/")
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("text/html", resp.headers.get("Content-Type", ""))
            body = resp.read().decode("utf-8")
            self.assertIn("ResonantAudio — Clean Node Pipeline", body)
            self.assertIn('id="canvas-bg"', body)

        req_js = urllib.request.Request(f"{base_url}/mockup.js")
        with urllib.request.urlopen(req_js, timeout=3.0) as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("javascript", resp.headers.get("Content-Type", ""))
            body_js = resp.read().decode("utf-8")
            self.assertIn("nodeStates", body_js)

        req_css = urllib.request.Request(f"{base_url}/style.css")
        with urllib.request.urlopen(req_css, timeout=3.0) as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("text/css", resp.headers.get("Content-Type", ""))
            body_css = resp.read().decode("utf-8")
            self.assertIn(".desktop-workbench", body_css)

        req_404 = urllib.request.Request(f"{base_url}/missing_nonexistent_file.xyz")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req_404, timeout=3.0)
        self.assertEqual(ctx.exception.code, 404)

        stop_res = server.m_stop()
        self.assertTrue(stop_res.m_is_ok(), f"Server stop failed: {stop_res.m_get_message()}")
        self.assertEqual(server.m_get_status(), HttpServerStatus.STOPPED)
        self.assertFalse(server.m_is_running())


if __name__ == "__main__":
    unittest.main()
