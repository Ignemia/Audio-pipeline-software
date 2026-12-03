"""GUI to backend contract: every REST path used by the web mockup is served by the API."""

import re
from pathlib import Path

from src.api.audio_stream import AudioStreamConstants
from src.api.routes import ApiRouteConstants
from src.config.schema import SettingsSchemaConstants


class GuiContractConstants:
    """Files and patterns scanned."""

    MOCKUP_DIR: Path = Path(__file__).resolve().parents[2] / "design" / "mockup"
    FILES: tuple = ("mockup.js", "review.js", "index.html", "review.html")
    MOCKUP_JS: str = "mockup.js"
    SCHEMA_FALLBACK_PATTERN: str = r"const SETTINGS_SCHEMA_FALLBACK_VERSION = (\d+);"
    SCHEMA_LITERAL_PATTERN: str = r"schema_version:\s*\d+"
    PATH_PATTERN: str = r"""['"`](/api/[A-Za-z0-9_/\-]*)"""
    TEMPLATE_TAIL: str = "${"
    WILDCARD_OPEN: str = "<"
    ROUTE_PREFIX: str = "ROUTE_"


class TestGuiBackendContract:
    """Static check that the GUI cannot call an endpoint the backend no longer has."""

    @classmethod
    def _served_patterns(cls) -> list:
        routes = [
            v
            for k, v in vars(ApiRouteConstants).items()
            if k.startswith(GuiContractConstants.ROUTE_PREFIX) and isinstance(v, str)
        ]
        routes.append(AudioStreamConstants.ROUTE_MONITOR_STREAM)
        return [re.compile("^" + re.sub(r"<[^>]+>", "[^/]+", r) + "$") for r in routes]

    @classmethod
    def _gui_paths(cls) -> set:
        found: set = set()
        for name in GuiContractConstants.FILES:
            path = GuiContractConstants.MOCKUP_DIR / name
            if path.is_file():
                found.update(
                    re.findall(GuiContractConstants.PATH_PATTERN, path.read_text(encoding="utf-8"))
                )
        return found

    def test_every_gui_path_is_served(self) -> None:
        served = self._served_patterns()
        unknown = []
        for gui_path in sorted(self._gui_paths()):
            candidate = gui_path.rstrip("/")
            # prefix-style paths (e.g. '/api/nodes/' + id, '/api/recordings/' + id) match a
            # parameterised route
            if any(
                p.match(candidate) or p.match(candidate + "/x") or p.match(candidate + "/x/y")
                for p in served
            ):
                continue
            unknown.append(gui_path)
        assert unknown == []

    def test_gui_references_a_meaningful_number_of_endpoints(self) -> None:
        assert len(self._gui_paths()) >= 15

    def test_gui_settings_schema_stamp_tracks_server_version(self) -> None:
        source = (GuiContractConstants.MOCKUP_DIR / GuiContractConstants.MOCKUP_JS).read_text(
            encoding="utf-8"
        )
        fallback = re.search(GuiContractConstants.SCHEMA_FALLBACK_PATTERN, source)
        assert fallback is not None
        assert int(fallback.group(1)) == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        assert re.search(GuiContractConstants.SCHEMA_LITERAL_PATTERN, source) is None
