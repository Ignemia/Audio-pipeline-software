"""The note inside a build about the sources it was made from."""

import json
from pathlib import Path


class BuildStamp:
    """Written by the builder, never by hand: a fingerprint and the files of the build."""

    KEY_FINGERPRINT: str = "fingerprint"
    KEY_FILES: str = "files"

    @staticmethod
    def s_Write(folder: Path, stamp: str, fingerprint: str) -> bool:
        """Note the fingerprint and every file that is in folder now."""
        try:
            files = [
                path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file()
            ]
            note = {BuildStamp.KEY_FINGERPRINT: fingerprint, BuildStamp.KEY_FILES: sorted(files)}
            (folder / stamp).write_text(json.dumps(note, indent=0) + "\n", encoding="utf-8")
            return True
        except OSError as exc:
            raise RuntimeError(f"The build could not be marked: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_IsCurrent(folder: Path, stamp: str, fingerprint: str) -> bool:
        """Whether the build in folder is complete and made from these sources."""
        try:
            note = json.loads((folder / stamp).read_text(encoding="utf-8"))
            if note[BuildStamp.KEY_FINGERPRINT] != fingerprint:
                return False
            return all((folder / name).is_file() for name in note[BuildStamp.KEY_FILES])
        except (OSError, ValueError, KeyError, TypeError):
            return False
        finally:
            pass
