"""ResonantAudio Model Context Protocol (MCP) external AI connector package."""

from src import AppMetadata, PackageInfoBase, PackageStatus


class McpPackageInfo(PackageInfoBase):
    """Identity descriptor for the Model Context Protocol (MCP) package."""

    PACKAGE_NAME: str = "src.mcp"

    def get_package_name(self) -> str:
        """Return the fully qualified package name."""
        return self.PACKAGE_NAME

    def get_version(self) -> str:
        """Return the package version."""
        return AppMetadata.VERSION

    def get_status(self) -> PackageStatus:
        """Return the package lifecycle status."""
        return PackageStatus.READY


__all__ = ["McpPackageInfo"]
