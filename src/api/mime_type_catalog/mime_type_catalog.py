"""Authoritative mapping of file extensions to HTTP MIME types."""

from typing import ClassVar


class MimeTypeCatalog:
    """Authoritative mapping of file extensions to HTTP MIME types."""

    MIME_MAP: ClassVar[dict[str, str]] = {
        ".html": "text/html; charset=utf-8",
        ".htm": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".svg": "image/svg+xml",
        ".woff2": "font/woff2",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".ico": "image/x-icon",
        ".wasm": "application/wasm",
        ".wav": "audio/wav",
        ".txt": "text/plain; charset=utf-8",
    }
    DEFAULT_MIME: str = "application/octet-stream"

    @staticmethod
    def s_GetMimeForExtension(extension: str) -> str:
        """Return MIME Content-Type string for given extension (e.g. '.html')."""
        try:
            return MimeTypeCatalog.MIME_MAP.get(
                extension.lower(), MimeTypeCatalog.DEFAULT_MIME
            )
        except Exception:
            return MimeTypeCatalog.DEFAULT_MIME
        finally:
            pass
