"""Keeps the built docs deck copy (docs/plans/deck_data) byte-identical to docs/deck_data."""

import shutil
from pathlib import Path

from tools.docs_extractor.extractor_constants import ExtractorConstants


class DeckDataMirror:
    """Copies new or changed deck data into the deck copy, removes stale files, checks drift."""

    def __init__(self, repo_root: Path | None = None) -> None:
        """Bind the source and mirror directories under the repository root."""
        try:
            root = (
                repo_root.resolve()
                if repo_root is not None
                else Path(__file__).resolve().parents[3]
            )
            self.__m_src_dir: Path = root / ExtractorConstants.DECK_DATA_REL
            self.__m_dst_dir: Path = root / ExtractorConstants.DECK_COPY_REL
        except Exception:
            raise
        finally:
            pass

    def m_sync(self) -> int:
        """Mirror docs/deck_data into the deck copy and return the number of files touched."""
        touched: int = 0
        try:
            if not self.__m_src_dir.is_dir():
                return touched
            src_files = self.__m_list_files(self.__m_src_dir)
            for rel in sorted(src_files):
                src = self.__m_src_dir / rel
                dst = self.__m_dst_dir / rel
                if dst.is_file() and dst.read_bytes() == src.read_bytes():
                    continue
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
                touched += 1
            for rel in sorted(self.__m_list_files(self.__m_dst_dir) - src_files):
                (self.__m_dst_dir / rel).unlink()
                touched += 1
            return touched
        except Exception as exc:
            raise RuntimeError(f"Failed mirroring deck data: {exc}") from exc
        finally:
            pass

    def m_verify(self) -> list[str]:
        """Return drift entries for files that are missing, stale, or different in the deck copy."""
        drifts: list[str] = []
        try:
            if not self.__m_src_dir.is_dir():
                return drifts
            src_files = self.__m_list_files(self.__m_src_dir)
            dst_files = self.__m_list_files(self.__m_dst_dir)
            for rel in sorted(src_files - dst_files):
                drifts.append(f"Deck copy missing: {rel}")
            for rel in sorted(dst_files - src_files):
                drifts.append(f"Deck copy stale: {rel}")
            for rel in sorted(src_files & dst_files):
                src_bytes = (self.__m_src_dir / rel).read_bytes()
                if src_bytes != (self.__m_dst_dir / rel).read_bytes():
                    drifts.append(f"Deck copy differs: {rel}")
            return drifts
        except Exception as exc:
            return [f"Deck copy verification error: {exc}"]
        finally:
            pass

    def __m_list_files(self, base: Path) -> set[str]:
        """Return POSIX relative paths of every file under base (empty when base is missing)."""
        try:
            if not base.is_dir():
                return set()
            return {path.relative_to(base).as_posix() for path in base.rglob("*") if path.is_file()}
        except Exception:
            raise
        finally:
            pass
