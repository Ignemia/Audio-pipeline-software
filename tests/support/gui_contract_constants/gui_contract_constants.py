"""Files and regex patterns scanned by TestGuiBackendContract."""

from pathlib import Path


class GuiContractConstants:
    """Files and patterns scanned."""

    MOCKUP_DIR: Path = Path(__file__).resolve().parents[3] / "design" / "mockup"
    FILES: tuple[str, ...] = ("mockup.js", "review.js", "index.html", "review.html")
    MOCKUP_JS: str = "mockup.js"
    SCHEMA_FALLBACK_PATTERN: str = r"const SETTINGS_SCHEMA_FALLBACK_VERSION = (\d+);"
    SCHEMA_LITERAL_PATTERN: str = r"schema_version:\s*\d+"
    PATH_PATTERN: str = r"""['"`](/api/[A-Za-z0-9_/\-]*)"""
    TEMPLATE_TAIL: str = "${"
    WILDCARD_OPEN: str = "<"
    ROUTE_PREFIX: str = "ROUTE_"
