"""Unit tests verifying StaticAssetService path resolution and path traversal guards."""

import os
from pathlib import Path

from src.api import HttpServerConstants, StaticAssetService
from tools.frontend_builder import BuildTarget


class TestStaticAssetService:
    """Test suite verifying path resolution, asset reading, and path traversal security."""

    def test_a_built_page_is_served(self, tmp_path: Path) -> None:
        """'/' and '' are index.html; the other page and the assets come by their names."""
        try:
            files = {"index.html": b"start", "review.html": b"review", "assets/index-1.js": b"code"}
            for name, content in files.items():
                (tmp_path / name).parent.mkdir(exist_ok=True)
                (tmp_path / name).write_bytes(content)
            service = StaticAssetService(root_dir=tmp_path)
            for address, content in {"/": b"start", "": b"start", **files}.items():
                resolved = service.m_resolve_asset_path(address)
                assert resolved is not None, address
                assert service.m_read_asset_bytes(resolved) == content
        except Exception:
            raise
        finally:
            pass

    def test_the_builder_writes_where_the_app_reads(self) -> None:
        """The folder of the web interface is named in the server and in the builder."""
        try:
            target = BuildTarget.s_Webapp()
            page = f"{HttpServerConstants.WEBAPP_REL_DIR}/{HttpServerConstants.DEFAULT_INDEX_FILE}"
            assert f"{target.m_output_dir}/{target.m_index}" == page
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
