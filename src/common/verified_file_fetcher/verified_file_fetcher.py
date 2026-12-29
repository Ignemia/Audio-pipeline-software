"""Download one file and save it, compared with its pinned SHA-256 where it has one."""

import time
from collections.abc import Callable
from io import BufferedIOBase
from pathlib import Path

from src.common.atomic_file_writer import AtomicFileWriter
from src.common.file_digest import FileDigest
from src.dsp_core import ServiceResult, StatusCode


class VerifiedFileFetcher:
    """Used for every model, licence and program file; nothing is saved on any error."""

    TIMEOUT_S: float = 30.0
    CHUNK_BYTES: int = 64 * 1024  # a slow server fills one in a second or two
    MAX_BYTES_UNKNOWN: int = 64 * 1024 * 1024  # neither the pin nor the server names a size
    MIN_BYTES_PER_S: int = 50_000  # a slower server is given up, it would block all others
    MSG_TOO_LARGE: str = "more than the {limit} bytes that were expected"
    MSG_INCOMPLETE: str = "ended before the announced {size} bytes"
    MSG_TOO_SLOW: str = "not complete after {seconds:.0f} s"
    MSG_CANCELLED: str = "stopped before it was complete"
    MSG_HASH: str = "Downloaded file SHA-256 does not match the pin"
    MSG_FAILED: str = "Download failed"
    MSG_NO_PIN: str = "No SHA-256 pin for the download"

    def __init__(
        self,
        opener: Callable[[str], bytes] | None = None,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> None:
        """opener replaces the network in tests; is_cancelled ends a download while it runs."""
        try:
            self.__m_opener: Callable[[str], bytes] | None = opener
            self.__m_is_cancelled: Callable[[], bool] = is_cancelled or (lambda: False)
        except Exception as exc:
            raise RuntimeError("Failed to initialize VerifiedFileFetcher") from exc
        finally:
            pass

    def __m_open(self, url: str, size_bytes: int) -> bytes:
        """Return the content of url; a cancelled download raises, so nothing is written."""
        try:
            if self.__m_opener is not None:
                content = self.__m_opener(url)
            else:
                content = self.s_UrlOpen(url, size_bytes, self.__m_is_cancelled)
            if self.__m_is_cancelled():
                raise OSError(self.MSG_CANCELLED)
            return content
        except Exception as exc:
            raise OSError(str(exc)) from exc
        finally:
            pass

    @staticmethod
    def s_UrlOpen(
        url: str, size_bytes: int = 0, is_cancelled: Callable[[], bool] = lambda: False
    ) -> bytes:
        """HTTP GET of at most size_bytes (0: as many as the server announces).

        The time allowed grows with the size. urllib is imported here: no network at import.
        """
        try:
            import urllib.request

            with urllib.request.urlopen(url, timeout=VerifiedFileFetcher.TIMEOUT_S) as reply:
                announced = int(reply.headers.get("Content-Length") or 0)
                limit = size_bytes or announced or VerifiedFileFetcher.MAX_BYTES_UNKNOWN
                content = VerifiedFileFetcher.s_ReadLimited(
                    reply, limit, is_cancelled=is_cancelled
                )
            if len(content) < announced:
                raise OSError(VerifiedFileFetcher.MSG_INCOMPLETE.format(size=announced))
            return content
        except Exception as exc:
            raise OSError(f"{url}: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_ReadLimited(
        source: BufferedIOBase,
        limit: int,
        clock: Callable[[], float] = time.monotonic,
        is_cancelled: Callable[[], bool] = lambda: False,
    ) -> bytes:
        """Read source to its end; raise when it is too long, too slow or cancelled."""
        try:
            allowed_s = VerifiedFileFetcher.TIMEOUT_S + limit / VerifiedFileFetcher.MIN_BYTES_PER_S
            deadline = clock() + allowed_s
            content = bytearray()
            # read1 takes what is there; read would wait for a full piece and hear no cancel.
            while chunk := source.read1(VerifiedFileFetcher.CHUNK_BYTES):
                if is_cancelled():
                    raise OSError(VerifiedFileFetcher.MSG_CANCELLED)
                content += chunk
                if len(content) > limit:
                    raise OSError(VerifiedFileFetcher.MSG_TOO_LARGE.format(limit=limit))
                if clock() > deadline:
                    raise OSError(VerifiedFileFetcher.MSG_TOO_SLOW.format(seconds=allowed_s))
            return bytes(content)
        except OSError:
            raise
        except Exception as exc:
            raise OSError(f"Reading the download failed: {exc}") from exc
        finally:
            pass

    def m_fetch(
        self, url: str, sha256: str, target: str | Path, size_bytes: int = 0
    ) -> ServiceResult[str]:
        """Save url as target if its content matches the pin; data is the path.

        size_bytes is the known size of the file; more is refused before it fills the memory.
        """
        try:
            if not sha256:
                return ServiceResult.s_Err(f"{self.MSG_NO_PIN}: {url}", StatusCode.ERROR, "")
            payload = self.__m_open(url, size_bytes)
            digest = FileDigest.s_OfBytes(payload)
            if digest != sha256.upper():
                return ServiceResult.s_Err(f"{self.MSG_HASH}: {digest}", StatusCode.ERROR, "")
            AtomicFileWriter.s_Write(target, payload)
            return ServiceResult.s_Ok(str(target), "")
        except Exception as exc:
            return ServiceResult.s_Err(f"{self.MSG_FAILED}: {exc}", StatusCode.ERROR, "")
        finally:
            pass

    def m_fetch_unpinned(self, url: str, target: str | Path) -> ServiceResult[str]:
        """Save url as target without a comparison: for licence texts, never for what runs."""
        try:
            AtomicFileWriter.s_Write(target, self.__m_open(url, 0))
            return ServiceResult.s_Ok(str(target), "")
        except Exception as exc:
            return ServiceResult.s_Err(f"{self.MSG_FAILED}: {exc}", StatusCode.ERROR, "")
        finally:
            pass
