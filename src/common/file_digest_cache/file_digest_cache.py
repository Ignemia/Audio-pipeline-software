"""SHA-256 fingerprints of files, computed once for as long as a file stays the same."""

from pathlib import Path
from typing import ClassVar

from src.common.file_digest import FileDigest
from src.dsp_core import ServiceResult, StatusCode


class FileDigestCache:
    """One cache for the whole process, so that no two users hash the same file again."""

    __m_known: ClassVar[dict[tuple[str, int, int], str]] = {}

    @staticmethod
    def s_OfFile(path: str) -> ServiceResult[str]:
        """Hash once per (path, size, mtime); a file that cannot be read is tried again."""
        try:
            info = Path(path).stat()
            key = (path, info.st_size, info.st_mtime_ns)
            digest = FileDigestCache.__m_known.get(key, "")
            if digest:
                return ServiceResult.s_Ok(digest)
            computed = FileDigest.s_OfFile(path)
            fingerprint = computed.m_get_data()
            if computed.m_is_ok() and fingerprint:
                FileDigestCache.__m_known[key] = fingerprint
            return computed
        except Exception as exc:
            message = f"{FileDigest.MSG_UNREADABLE}: {path} ({exc})"
            return ServiceResult.s_Err(message, StatusCode.ERROR, "")
        finally:
            pass
