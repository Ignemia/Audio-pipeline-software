"""ResonantAudio HTTP API and control plane package."""

from src import AppMetadata, PackageInfoBase, PackageStatus
from src.api.server import (
    HttpControlServerService,
    HttpServerConstants,
    HttpServerStatus,
    MimeTypeCatalog,
    ResonantHttpRequestHandler,
    StaticAssetService,
)


class ApiPackageInfo(PackageInfoBase):
    """Identity descriptor for the HTTP API server and control plane package."""

    PACKAGE_NAME: str = "src.api"

    def m_get_package_name(self) -> str:
        """Return the fully qualified package name."""
        return self.PACKAGE_NAME

    def m_get_version(self) -> str:
        """Return the package version."""
        return AppMetadata.VERSION

    def m_get_status(self) -> PackageStatus:
        """Return the package lifecycle status."""
        return PackageStatus.READY


__all__ = [
    "ApiPackageInfo",
    "HttpServerStatus",
    "HttpServerConstants",
    "MimeTypeCatalog",
    "StaticAssetService",
    "ResonantHttpRequestHandler",
    "HttpControlServerService",
]
