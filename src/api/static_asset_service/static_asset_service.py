"""Static asset resolution and safe file reading with path-traversal guards."""

from pathlib import Path

from src.api.http_server_constants import HttpServerConstants
from src.api.mime_type_catalog import MimeTypeCatalog


class StaticAssetService:
    """Resolves, sanitizes, and reads static assets safely within root_dir."""

    def __init__(self, root_dir: Path) -> None:
        """Resolve and pin static asset serving root directory."""
        try:
            self.__m_root_dir: Path = root_dir.resolve()
        except Exception:
            raise
        finally:
            pass

    def m_get_root_dir(self) -> Path:
        """Return the resolved root directory."""
        try:
            return self.__m_root_dir
        except Exception:
            return self.__m_root_dir
        finally:
            pass

    def m_resolve_asset_path(self, url_path: str) -> Path | None:
        """Sanitize url_path and resolve to an absolute path within root_dir, or return None."""
        try:
            clean_path = url_path.split("?")[0].split("#")[0].strip()
            if clean_path in ("", "/"):
                clean_path = HttpServerConstants.DEFAULT_INDEX_FILE

            rel_path = clean_path.lstrip("/\\")
            candidate = (self.__m_root_dir / rel_path).resolve()

            if candidate.is_relative_to(self.__m_root_dir) and candidate.is_file():
                return candidate
            return None
        except (ValueError, OSError):
            return None
        finally:
            pass

    def m_read_asset_bytes(self, asset_path: Path) -> bytes | None:
        """Read and return asset binary content, or None on error."""
        try:
            return asset_path.read_bytes()
        except OSError:
            return None
        finally:
            pass

    def m_get_mime_type(self, asset_path: Path) -> str:
        """Return authoritative MIME type based on file suffix."""
        try:
            return MimeTypeCatalog.s_GetMimeForExtension(asset_path.suffix)
        except Exception:
            return MimeTypeCatalog.DEFAULT_MIME
        finally:
            pass

    def m_asset_exists(self, url_path: str) -> bool:
        """Check whether an asset exists without loading its contents."""
        try:
            return self.m_resolve_asset_path(url_path) is not None
        except Exception:
            return False
        finally:
            pass
