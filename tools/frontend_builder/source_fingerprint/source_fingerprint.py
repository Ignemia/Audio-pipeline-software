"""The fingerprint of the files that decide a build."""

import hashlib
import os
from pathlib import Path

from tools.frontend_builder.builder_constants import BuilderConstants


class SourceFingerprint:
    """The same files give the same text on every system, whatever their line endings."""

    @staticmethod
    def s_OfFiles(root: Path, sources: tuple[str, ...]) -> str:
        """Hash the names and contents of these files and folders; a missing one is left out."""
        try:
            digest = hashlib.sha256()
            for name in sorted(SourceFingerprint.c_ListFiles(root, sources)):
                content = (root / name).read_bytes().replace(b"\r\n", b"\n")
                # The length keeps the end of one file from counting as the start of the next.
                digest.update(f"{name}\n{len(content)}\n".encode())
                digest.update(content)
            return digest.hexdigest()
        except OSError as exc:
            raise RuntimeError(f"A source file cannot be read: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_ListFiles(root: Path, sources: tuple[str, ...]) -> set[str]:
        """The files with their paths from root, with forward slashes."""
        try:
            found = {name for name in sources if (root / name).is_file()}
            for name in sources:
                for folder, subfolders, files in os.walk(root / name):
                    subfolders[:] = [
                        entry
                        for entry in subfolders
                        if entry not in BuilderConstants.SKIPPED_FOLDERS
                    ]
                    base = Path(folder).relative_to(root).as_posix()
                    found.update(
                        f"{base}/{file}" for file in files if SourceFingerprint.c_Counts(file)
                    )
            return found
        except OSError as exc:
            raise RuntimeError(f"The sources cannot be listed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_Counts(file_name: str) -> bool:
        """Whether a file belongs to the sources."""
        try:
            return file_name not in BuilderConstants.SKIPPED_FILES and not file_name.endswith(
                BuilderConstants.SKIPPED_ENDINGS
            )
        except Exception:
            return True
        finally:
            pass
