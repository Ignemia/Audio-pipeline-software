"""SHA-256 fingerprints of files, computed once for as long as a file stays the same."""

from pathlib import Path
from typing import ClassVar

from src.common.file_digest import FileDigest


class FileDigestCache:
    """One cache for the whole process, so that no two users hash the same file again."""

    __m_known: ClassVar[dict[tuple[str, int, int], str]] = {}

    @staticmethod
    def s_OfFile(path: str) -> str:
        """Hash once per (path, size, mtime); empty when the file cannot be read."""
        try:
            info = Path(path).stat()
            key = (path, info.st_size, info.st_mtime_ns)
            digest = FileDigestCache.__m_known.get(key, "")
            if not digest:
                digest = FileDigest.s_OfFile(path)
                FileDigestCache.__m_known[key] = digest
            return digest
        except Exception:
            return ""
        finally:
            pass
