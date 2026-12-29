"""The npm packages of the frontend workspace."""

import platform
import sys
from pathlib import Path

from tools.frontend_builder.builder_constants import BuilderConstants
from tools.frontend_builder.node_tools import NodeTools
from tools.frontend_builder.source_fingerprint import SourceFingerprint


class NpmPackages:
    """Installed again only when the lock file changed, or for another kind of computer."""

    def __init__(self, root: Path, tools: NodeTools) -> None:
        """root is the checkout."""
        try:
            self.__m_root: Path = root
            self.__m_tools: NodeTools = tools
            self.__m_folder: Path = root / BuilderConstants.MODULES_DIR
            self.__m_marker: Path = self.__m_folder / BuilderConstants.PACKAGES_MARKER
        except Exception as exc:
            raise RuntimeError(f"No npm packages: {exc}") from exc
        finally:
            pass

    def __m_wanted_mark(self) -> str:
        """The lock file and the system: some packages hold programs for one system only."""
        try:
            lock = SourceFingerprint.s_OfFiles(self.__m_root, (BuilderConstants.LOCK_FILE,))
            return f"{lock} {sys.platform} {platform.machine().lower()}\n"
        except Exception:
            raise
        finally:
            pass

    def m_ensure(self) -> bool:
        """Install the packages if needed; returns whether it did.

        A folder that is a link belongs to another checkout: "npm ci" would empty it there.
        """
        try:
            if self.__m_folder.is_symlink() or self.__m_folder.is_junction():
                if not (self.__m_root / BuilderConstants.VITE_SCRIPT).is_file():
                    raise RuntimeError(BuilderConstants.MSG_LINK_EMPTY)
                print(BuilderConstants.MSG_LINKED, flush=True)
                return False
            wanted = self.__m_wanted_mark()
            if self.__m_marker.is_file() and self.__m_marker.read_text(encoding="utf-8") == wanted:
                return False
            npm = self.__m_tools.m_find_npm()
            print(BuilderConstants.MSG_INSTALLING, flush=True)
            # A stopped installation must not count as done.
            self.__m_marker.unlink(missing_ok=True)
            self.__m_tools.m_run(
                "npm ci",
                [npm, *BuilderConstants.NPM_INSTALL_ARGUMENTS],
                self.__m_root / BuilderConstants.FRONTEND_DIR,
            )
            self.__m_marker.write_text(wanted, encoding="utf-8", newline="\n")
            return True
        except OSError as exc:
            raise RuntimeError(f"The npm packages cannot be checked: {exc}") from exc
        finally:
            pass
