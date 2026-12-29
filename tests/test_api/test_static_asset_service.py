"""Unit tests verifying StaticAssetService path resolution and path traversal guards."""

import os
from pathlib import Path

from src.api import HttpServerConstants, StaticAssetService


class TestStaticAssetService:
    """Test suite verifying path resolution, asset reading, and path traversal security."""

    def setup_method(self) -> bool:
        """Bind StaticAssetService to repository mockup directory."""
        try:
            repo_root = Path(__file__).resolve().parent.parent.parent
            self.m_mockup_dir: Path = repo_root / HttpServerConstants.WEBAPP_REL_DIR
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

    def test_files_next_to_the_root_are_never_served(self, tmp_path: Path) -> None:
        """Every way out of the root leads to a file that exists, and gets None all the same."""
        try:
            root = tmp_path / "dist"
            sibling = tmp_path / "dist-private"  # its name starts like the root's
            for folder in (root / "assets", sibling):
                folder.mkdir(parents=True)
            (root / "index.html").write_text("page", encoding="utf-8")
            secret = tmp_path / "secret.txt"
            sibling_secret = sibling / "secret.txt"
            for file in (secret, sibling_secret):
                file.write_text("secret", encoding="utf-8")
            service = StaticAssetService(root_dir=root)
            assert service.m_resolve_asset_path("/index.html") == (root / "index.html").resolve()

            ways_out = {
                "../secret.txt": secret,
                "/../secret.txt": secret,
                "/assets/../../secret.txt": secret,
                "../dist-private/secret.txt": sibling_secret,
            }
            if os.sep == "\\":  # elsewhere no drive letters, and a backslash is a plain letter
                ways_out[str(secret)] = secret
                ways_out["..\\secret.txt"] = secret
                ways_out["/assets\\..\\..\\secret.txt"] = secret
            for path, target in ways_out.items():
                # The service drops leading slashes first; what is left points at the file.
                assert (root / path.lstrip("/")).resolve() == target.resolve()
                assert target.is_file()
                assert service.m_resolve_asset_path(path) is None, path
        except Exception:
            raise
        finally:
            pass
