"""GUI to backend contract: every REST path used by the web mockup is served by the API."""

import re

from src.api import (
    ApiRouteConstants,
    AudioStreamConstants,
    SpectrumStreamConstants,
    TelemetryStreamConstants,
    VadHookConstants,
)
from src.config import EqPresetLibraryConstants, SettingsSchemaConstants
from tests.support.gui_contract_constants import GuiContractConstants


class TestGuiBackendContract:
    """Static check that the GUI cannot call an endpoint the backend no longer has."""

    @classmethod
    def c_ServedPatterns(cls) -> list[re.Pattern[str]]:
        """Compile regex matchers for all registered backend REST and stream routes."""
        try:
            routes = [
                v
                for k, v in vars(ApiRouteConstants).items()
                if k.startswith(GuiContractConstants.ROUTE_PREFIX) and isinstance(v, str)
            ]
            routes.append(AudioStreamConstants.ROUTE_MONITOR_STREAM)
            routes.append(SpectrumStreamConstants.ROUTE_SPECTRUM_STREAM)
            routes.append(TelemetryStreamConstants.ROUTE_TELEMETRY_STREAM)
            routes.append(TelemetryStreamConstants.ROUTE_TELEMETRY_STREAM_STATUS)
            routes.extend(
                [
                    VadHookConstants.ROUTE_VAD_STREAM,
                    VadHookConstants.ROUTE_VAD_STATUS,
                    VadHookConstants.ROUTE_VAD_TEST,
                ]
            )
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

    def test_every_gui_path_is_served(self) -> None:
        """Verify every /api/* URL referenced by frontend matches a served backend route."""
        try:
            served = self.c_ServedPatterns()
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
