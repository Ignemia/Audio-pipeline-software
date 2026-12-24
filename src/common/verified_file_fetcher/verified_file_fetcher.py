"""Download one file, compare it with its pinned SHA-256 and save it."""

from collections.abc import Callable
from pathlib import Path

from src.common.atomic_file_writer import AtomicFileWriter
from src.common.file_digest import FileDigest
from src.dsp_core import ServiceResult, StatusCode


class VerifiedFileFetcher:
    """Used for every model, licence and program file; nothing is saved on any error."""

    TIMEOUT_S: float = 30.0
    MSG_HASH: str = "Downloaded file SHA-256 does not match the pin"
    MSG_FAILED: str = "Download failed"

    def __init__(self, opener: Callable[[str], bytes] | None = None) -> None:
        """opener replaces the network in tests."""
        try:
            self.__m_opener: Callable[[str], bytes] = opener or VerifiedFileFetcher.s_UrlOpen
        except Exception as exc:
            raise RuntimeError("Failed to initialize VerifiedFileFetcher") from exc
        finally:
            pass

    @staticmethod
    def s_UrlOpen(url: str) -> bytes:
        """HTTP GET with a timeout (urllib imported lazily: no network at import)."""
        try:
            import urllib.request

            with urllib.request.urlopen(url, timeout=VerifiedFileFetcher.TIMEOUT_S) as reply:
                return bytes(reply.read())
        except Exception as exc:
            raise OSError(f"{url}: {exc}") from exc
        finally:
            pass

    def m_fetch(self, url: str, sha256: str, target: str | Path) -> ServiceResult[str]:
        """Save url as target; data is the path. An empty sha256 skips the comparison."""
        try:
            payload = self.__m_opener(url)
            digest = FileDigest.s_OfBytes(payload)
            if sha256 and digest != sha256.upper():
                return ServiceResult.s_Err(f"{self.MSG_HASH}: {digest}", StatusCode.ERROR, "")
            AtomicFileWriter.s_Write(target, payload)
            return ServiceResult.s_Ok(str(target), "")
        except Exception as exc:
            return ServiceResult.s_Err(f"{self.MSG_FAILED}: {exc}", StatusCode.ERROR, "")
        finally:
            pass
