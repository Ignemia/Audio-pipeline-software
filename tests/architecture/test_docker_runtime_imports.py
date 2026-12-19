"""The Docker runtime stage must copy every repo package the app imports at start-up."""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class TestDockerRuntimeImports:
    """Guards against `ModuleNotFoundError` in the image (nothing else builds that stage)."""

    @staticmethod
    def c_CopiedSources() -> set[str]:
        """Source paths of the COPY lines in the runtime stage (without --from copies)."""
        try:
            text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
            stage = text[text.index("AS runtime") :]
            copied: set[str] = set()
            for line in re.findall(r"(?m)^COPY (?!--from)(.+)$", stage):
                copied.update(line.split()[:-1])
            return copied
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_ImportedModules() -> set[str]:
        """Dotted non-src repo modules imported anywhere in src/ or main.py."""
        try:
            packages = {p.name for p in ROOT.iterdir() if (p / "__init__.py").is_file()} - {"src"}
            found: set[str] = set()
            for path in [ROOT / "main.py", *(ROOT / "src").rglob("*.py")]:
                for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                    names: list[str] = []
                    if isinstance(node, ast.ImportFrom) and node.module:
                        names = [node.module]
                    elif isinstance(node, ast.Import):
                        names = [alias.name for alias in node.names]
                    found.update(n for n in names if n.split(".")[0] in packages)
            return found
        except Exception:
            raise
        finally:
            pass

    def test_every_imported_repo_package_is_copied(self) -> None:
        """Each imported module is covered by a copied file or directory."""
        try:
            copied = self.c_CopiedSources()
            assert "src" in copied
            for module in sorted(self.c_ImportedModules()):
                parts = module.split(".")
                prefixes = {"/".join(parts[: i + 1]) for i in range(len(parts))}
                assert prefixes & copied, f"{module} is imported but not copied into the image"
                if parts[0] not in copied:
                    assert f"{parts[0]}/__init__.py" in copied
        except Exception:
            raise
        finally:
            pass
