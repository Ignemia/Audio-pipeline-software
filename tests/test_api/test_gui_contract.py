"""GUI to backend contract: every REST path used by the webapp is served by the API."""

import importlib
import re
from pathlib import Path

import pytest

from src.api import AudioStreamConstants
from src.app import AppLaunchOptions, ApplicationLauncher, LaunchStorageFactory
from src.audio import DeviceDiscoveryService, LoopbackReferenceService
from src.config import (
    EqPresetLibraryConstants,
    SettingsExportConstants,
    SettingsSchemaConstants,
)
from src.config.import_report_paths import ImportReportPaths
from src.dsp_nodes.eq import EqPresetCatalog
from tests.support.gui_contract_constants import GuiContractConstants
from tests.support.http_server_capture import HttpServerCapture
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider
from tests.support.mock_audio_stream_factory import MockAudioStreamFactory
from tests.support.mock_loopback_factory import MockLoopbackFactory

application_launcher = importlib.import_module(
    "src.app.application_launcher.application_launcher"
)


class TestGuiBackendContract:
    """Static check that the GUI cannot call an endpoint the backend no longer has."""

    @classmethod
    def c_ServedPatterns(
        cls, folder: Path, monkeypatch: pytest.MonkeyPatch
    ) -> list[re.Pattern[str]]:
        """Matchers for the routes and streams the app itself would serve."""
        try:
            served = HttpServerCapture()
            monkeypatch.setattr(application_launcher, "HttpControlServerService", served)
            monkeypatch.setattr(  # a start describes the cut-off takes it finds there
                LaunchStorageFactory, "m_get_recordings_dir", lambda _storage: folder / "rec"
            )
            launcher = ApplicationLauncher(
                AppLaunchOptions(m_config_dir=folder / "cfg", m_is_no_persist=True),
                discovery=DeviceDiscoveryService(backend=MockAudioBackendProvider()),
                stream_factory=MockAudioStreamFactory(),
                loopback_service=LoopbackReferenceService(factory=MockLoopbackFactory()),
            )
            try:
                assert launcher.m_start().m_is_err()  # the captured server does not start
            finally:
                launcher.m_stop()
            routes = [route.m_get_template() for route in served.m_router.m_routes]
            routes.extend(stream.m_get_route() for stream in served.m_streams)
            routes.append(AudioStreamConstants.ROUTE_MONITOR_STREAM)  # the handler's own
            assert served.m_router.m_routes and served.m_streams
            return [re.compile("^" + re.sub(r"<[^>]+>", "[^/]+", r) + "$") for r in routes]
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_GuiPaths(cls) -> set[str]:
        """Scan frontend/webapp/src TS and Vue files for API endpoint string literals."""
        try:
            found: set[str] = set()
            src_dir = GuiContractConstants.WEBAPP_SRC_DIR
            for ext in ("*.ts", "*.vue"):
                for path in sorted(src_dir.rglob(ext)):
                    found.update(
                        re.findall(
                            GuiContractConstants.PATH_PATTERN,
                            path.read_text(encoding="utf-8"),
                        )
                    )
            return found
        except Exception:
            raise
        finally:
            pass

    def test_every_gui_path_is_served(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify every /api/* URL referenced by frontend matches a served backend route."""
        try:
            served = self.c_ServedPatterns(tmp_path, monkeypatch)
            unknown: list[str] = []
            for gui_path in sorted(self.c_GuiPaths()):
                candidate = gui_path.rstrip("/")
                if any(
                    p.match(candidate)
                    or p.match(candidate + "/x")
                    or p.match(candidate + "/x/y")
                    for p in served
                ):
                    continue
                unknown.append(gui_path)
            assert unknown == []
        except Exception:
            raise
        finally:
            pass

    def test_gui_references_a_meaningful_number_of_endpoints(self) -> None:
        """Ensure contract scanner discovers at least 15 distinct API endpoints."""
        try:
            assert len(self.c_GuiPaths()) >= 15
        except Exception:
            raise
        finally:
            pass

    def test_gui_settings_schema_stamp_tracks_server_version(self) -> None:
        """Ensure frontend settings schema fallback constant matches server schema version."""
        try:
            source = (
                GuiContractConstants.WEBAPP_SRC_DIR / GuiContractConstants.DEFAULTS_TS_REL
            ).read_text(encoding="utf-8")
            fallback = re.search(GuiContractConstants.SCHEMA_FALLBACK_PATTERN, source)
            assert fallback is not None
            assert int(fallback.group(1)) == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            assert re.search(GuiContractConstants.SCHEMA_LITERAL_PATTERN, source) is None
        except Exception:
            raise
        finally:
            pass

    def test_gui_export_fallback_name_matches_the_server(self) -> None:
        """A download without a server name is called as the server would call it."""
        try:
            source = (
                GuiContractConstants.WEBAPP_SRC_DIR
                / GuiContractConstants.SETTINGS_TRANSFER_TS_REL
            ).read_text(encoding="utf-8")
            fallback = re.search(GuiContractConstants.EXPORT_FALLBACK_PATTERN, source)
            assert fallback is not None
            assert fallback.group(1) == SettingsExportConstants.FALLBACK_FILENAME
        except Exception:
            raise
        finally:
            pass

    def test_gui_preset_name_limit_matches_the_server(self) -> None:
        """The name field of a preset stops where the server refuses the name."""
        try:
            source = (
                GuiContractConstants.WEBAPP_SRC_DIR / GuiContractConstants.EQ_PRESETS_TS_REL
            ).read_text(encoding="utf-8")
            limit = re.search(GuiContractConstants.PRESET_NAME_MAX_PATTERN, source)
            assert limit is not None
            assert int(limit.group(1)) == EqPresetLibraryConstants.MAX_TITLE_CHARS
        except Exception:
            raise
        finally:
            pass

    def test_gui_saved_preset_names_match_the_server(self) -> None:
        """The page and the server write and reserve the same preset names."""
        try:
            source = (
                GuiContractConstants.WEBAPP_SRC_DIR / GuiContractConstants.EQ_PRESETS_TS_REL
            ).read_text(encoding="utf-8")
            flat = re.search(GuiContractConstants.FLAT_PRESET_PATTERN, source)
            prefix = re.search(GuiContractConstants.OWN_PREFIX_PATTERN, source)
            separator = re.search(GuiContractConstants.KEY_SEPARATOR_PATTERN, source)
            custom = re.search(GuiContractConstants.CUSTOM_NAME_PATTERN, source)
            assert flat is not None and prefix is not None
            assert separator is not None and custom is not None
            assert flat.group(1) == EqPresetCatalog.FLAT_ID
            own_reference = prefix.group(1) + separator.group(1)
            assert own_reference == EqPresetLibraryConstants.ACTIVE_OWN_PREFIX
            assert (custom.group(1),) == EqPresetLibraryConstants.RESERVED_TITLES
        except Exception:
            raise
        finally:
            pass

    def test_gui_names_every_section_of_an_import_report(self) -> None:
        """No section of the report appears under its raw key."""
        try:
            source = (
                GuiContractConstants.WEBAPP_SRC_DIR / GuiContractConstants.SETTINGS_TRANSFER_TS_REL
            ).read_text(encoding="utf-8")
            table = re.search(GuiContractConstants.SECTION_LABELS_PATTERN, source, re.DOTALL)
            assert table is not None
            named = set(re.findall(GuiContractConstants.OBJECT_KEY_PATTERN, table.group(1)))
            path_syntax = ("SEPARATOR", "INDEX_OPEN", "INDEX_CLOSE")
            paths = [
                value
                for name, value in vars(ImportReportPaths).items()
                if name.isupper() and name not in path_syntax and isinstance(value, str)
            ]
            assert ImportReportPaths.LIVE in paths and ImportReportPaths.PERSIST in paths
            sections = {path.split(ImportReportPaths.SEPARATOR)[0] for path in paths}
            assert sections <= named
        except Exception:
            raise
        finally:
            pass
