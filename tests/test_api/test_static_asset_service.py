"""Unit tests verifying StaticAssetService path resolution and path traversal guards."""

from pathlib import Path

from src.api import HttpServerConstants, StaticAssetService


class TestStaticAssetService:
    """Test suite verifying path resolution, asset reading, and path traversal security."""

    def setup_method(self) -> bool:
        """Bind StaticAssetService to repository mockup directory."""
        try:
            repo_root = Path(__file__).resolve().parent.parent.parent
            self.m_mockup_dir: Path = repo_root / HttpServerConstants.MOCKUP_REL_DIR
            self.m_static_service: StaticAssetService = StaticAssetService(
                root_dir=self.m_mockup_dir
            )
            return True
        except Exception:
            raise
        finally:
            pass

    def test_root_resolves_to_index_html(self) -> None:
        """Verify that '/' and '' resolve to index.html in the mockup directory."""
        try:
            resolved = self.m_static_service.m_resolve_asset_path("/")
            assert resolved is not None
            assert resolved.name == "index.html"
            assert self.m_static_service.m_asset_exists("/")
        except Exception:
            raise
        finally:
            pass

    def test_webapp_dist_assets_exist(self) -> None:
        """Verify that built Vite index.html, review.html, and assets/ resolve cleanly."""
        try:
            for filename in ("index.html", "review.html"):
                resolved = self.m_static_service.m_resolve_asset_path(filename)
                assert resolved is not None, f"Asset {filename} failed to resolve"
                assert resolved.is_file()
                content = self.m_static_service.m_read_asset_bytes(resolved)
                assert content is not None
                assert len(content) > 0
            asset_files = list((self.m_mockup_dir / "assets").glob("*"))
            assert len(asset_files) >= 2
        except Exception:
            raise
        finally:
            pass

    def test_path_traversal_attack_prevention(self) -> None:
        """Verify that directory traversal attempts outside the mockup root are rejected."""
        try:
            malicious_paths = [
                "../../pyproject.toml",
                "../mockup/../../README.md",
                "/../../../../Windows/System32/drivers/etc/hosts",
                "../",
                "..\\..\\pyproject.toml",
            ]
            for path in malicious_paths:
                assert self.m_static_service.m_resolve_asset_path(path) is None, (
                    f"Path traversal not blocked for: {path}"
                )
        except Exception:
            raise
        finally:
            pass
