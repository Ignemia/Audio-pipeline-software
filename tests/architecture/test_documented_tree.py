"""Architectural guard: section 11 of ARCHITECTURE.md names every class folder of src/."""

import re
from pathlib import Path


class TestDocumentedTree:
    """The directory tree in ARCHITECTURE.md keeps up with the class folders of src/."""

    def test_every_class_folder_of_src_is_named(self) -> None:
        """A class folder missing from section 11 fails the gate."""
        try:
            repo = Path(__file__).resolve().parents[2]
            document = (repo / "ARCHITECTURE.md").read_text(encoding="utf-8")
            tree = document.split("## 11. Directory Structure", 1)[1].split("\n## 12.", 1)[0]
            named = set(re.findall(r"\w+", tree))
            folders = [
                source.parent
                for source in (repo / "src").rglob("*.py")
                if source.stem == source.parent.name
            ]
            assert folders, "src/ holds no class folder"
            missing = sorted(
                folder.relative_to(repo).as_posix()
                for folder in folders
                if folder.name not in named
            )
            assert missing == []
        except Exception:
            raise
        finally:
            pass
