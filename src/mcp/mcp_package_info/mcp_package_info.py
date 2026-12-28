"""Model Context Protocol package metadata descriptor."""

from src import PackageInfoBase, PackageStatus


class McpPackageInfo(PackageInfoBase):
    """Identity descriptor for the Model Context Protocol (MCP) package."""

    PACKAGE_NAME: str = "src.mcp"
    STATUS: PackageStatus = PackageStatus.INITIALIZING  # nothing implemented yet
