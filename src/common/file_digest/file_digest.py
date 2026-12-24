"""SHA-256 fingerprints of files and downloads."""

import hashlib


class FileDigest:
    """Upper-case hex, as the pins in this project are written."""

    CHUNK_BYTES: int = 1 << 20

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
    def s_OfFile(path: str) -> str:
        """Return the fingerprint of a file, or an empty string when it cannot be read."""
        try:
            digest = hashlib.sha256()
            with open(path, "rb") as handle:
                for chunk in iter(lambda: handle.read(FileDigest.CHUNK_BYTES), b""):
                    digest.update(chunk)
            return digest.hexdigest().upper()
        except Exception:
            return ""
        finally:
            pass
