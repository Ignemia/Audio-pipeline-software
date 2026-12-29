"""SHA-256 fingerprints of files and downloads."""

import hashlib

from src.dsp_core import ServiceResult, StatusCode


class FileDigest:
    """Upper-case hex, as the pins in this project are written."""

    CHUNK_BYTES: int = 1 << 20
    MSG_UNREADABLE: str = "File cannot be read (in use, or no access)"

    @staticmethod
    def s_OfBytes(payload: bytes) -> str:
        """Return the fingerprint of data in memory."""
        try:
            return hashlib.sha256(payload).hexdigest().upper()
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def s_OfFile(path: str) -> ServiceResult[str]:
        """Return the fingerprint of a file, or an error that says it cannot be read."""
        try:
            digest = hashlib.sha256()
            with open(path, "rb") as handle:
                for chunk in iter(lambda: handle.read(FileDigest.CHUNK_BYTES), b""):
                    digest.update(chunk)
            return ServiceResult.s_Ok(digest.hexdigest().upper())
        except Exception as exc:
            message = f"{FileDigest.MSG_UNREADABLE}: {path} ({exc})"
            return ServiceResult.s_Err(message, StatusCode.ERROR, "")
        finally:
            pass
