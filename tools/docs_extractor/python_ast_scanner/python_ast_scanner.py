"""Reads the Python source trees via AST into one record per file."""

import ast
from pathlib import Path

from tools.docs_extractor.cfg_builder import CfgBuilder
from tools.docs_extractor.class_record import ClassRecord
from tools.docs_extractor.extractor_constants import ExtractorConstants
from tools.docs_extractor.file_record import FileRecord
from tools.docs_extractor.method_record import MethodRecord


class PythonAstScanner:
    """Finds the Python files of the repository and records their imports and classes."""

    def __init__(self, repo_root: Path) -> None:
        """Bind repository root and initialize CFG builder."""
        try:
            self.__m_repo_root: Path = repo_root.resolve()
            self.__m_cfg_builder: CfgBuilder = CfgBuilder()
        except Exception:
            raise
        finally:
            pass

    def m_scan(self) -> list[FileRecord]:
        """Return the records of all files under the configured roots, in path order."""
        try:
            files = [self.__m_parse_file(path) for path in self.__m_collect_python_files()]
            self.__m_require_unique_ids(files)
            return files
        except Exception as exc:
            raise RuntimeError(f"Python AST scan failed: {exc}") from exc
        finally:
            pass

    def __m_require_unique_ids(self, files: list[FileRecord]) -> bool:
        """Raise if two classes would share an address or, whatever the case, a file name."""
        try:
            file_by_id: dict[str, str] = {}
            for record in (record for file in files for record in file.m_classes):
                key = record.m_class_id.casefold()
                if key in file_by_id:
                    places = f"{file_by_id[key]}, {record.m_file}"
                    raise ValueError(f"two classes are named {record.m_class_id}: {places}")
                file_by_id[key] = record.m_file
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_collect_python_files(self) -> list[Path]:
        """Return deterministically sorted list of Python files under target roots."""
        files: list[Path] = []
        try:
            for scan_dir in ExtractorConstants.SCAN_DIRS:
                root = self.__m_repo_root / scan_dir
                if root.is_dir():
                    files.extend(
                        path
                        for path in sorted(root.rglob("*.py"))
                        if "__pycache__" not in path.parts
                    )
            for file_name in ExtractorConstants.SCAN_FILES:
                candidate = self.__m_repo_root / file_name
                if candidate.is_file():
                    files.append(candidate)
            return sorted(set(files))
        except Exception:
            raise
        finally:
            pass

    def __m_parse_file(self, py_path: Path) -> FileRecord:
        """Parse one file; record its imports, its top-level classes and its own functions."""
        try:
            rel = py_path.relative_to(self.__m_repo_root).as_posix()
            dotted_name = self.__m_module_name_from_rel(rel)
            module = self.__m_top_module(dotted_name)
            tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=rel)
            imported_names, imported_modules = self.__m_collect_imports(tree)
            classes = [
                ClassRecord(
                    m_class_id=node.name,
                    m_name=node.name,
                    m_module=module,
                    m_file=rel,
                    m_line=node.lineno,
                    m_doc=self.__m_first_doc_line(node),
                    m_bases=tuple(ast.unparse(base) for base in node.bases),
                    m_methods=self.__m_read_functions(node),
                    m_imported_names=imported_names,
                    m_exported_names=(node.name,),
                )
                for node in tree.body
                if isinstance(node, ast.ClassDef)
            ]
            functions = self.__m_read_functions(tree)
            if functions:
                classes.append(
                    ClassRecord(
                        m_class_id=dotted_name,
                        m_name=f"functions of {dotted_name.removeprefix('src.')}",
                        m_module=module,
                        m_file=rel,
                        m_line=1,
                        m_doc=self.__m_first_doc_line(tree),
                        m_bases=(),
                        m_methods=functions,
                        m_imported_names=imported_names,
                        m_exported_names=tuple(item.m_name for item in functions),
                        m_is_class=False,
                    )
                )
            return FileRecord(module, imported_modules, tuple(classes))
        except Exception as exc:
            raise RuntimeError(f"Failed parsing {py_path}: {exc}") from exc
        finally:
            pass

    def __m_read_functions(self, owner: ast.ClassDef | ast.Module) -> tuple[MethodRecord, ...]:
        """Record every function of a class or file, each followed by the functions inside it."""
        try:
            return tuple(
                MethodRecord(
                    m_name=name,
                    m_signature=self.__m_format_signature(function_node),
                    m_doc=self.__m_first_doc_line(function_node),
                    m_graph=graph,
                )
                for item in owner.body
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                and not self.__m_is_overload(item)
                for name, function_node, graph in self.__m_cfg_builder.m_build_all(item)
            )
        except Exception:
            raise
        finally:
            pass

    def __m_first_doc_line(
        self, node: ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
    ) -> str:
        """Return the first line of a docstring, or an empty text without one."""
        try:
            return (ast.get_docstring(node) or "").split("\n", 1)[0]
        except Exception:
            raise
        finally:
            pass

    def __m_module_name_from_rel(self, rel: str) -> str:
        """Convert POSIX relative file path into Python dotted module name."""
        try:
            stripped = rel[:-3] if rel.endswith(".py") else rel
            parts = stripped.split("/")
            if parts and parts[-1] == "__init__":
                parts = parts[:-1]
            return ".".join(parts)
        except Exception:
            raise
        finally:
            pass

    def __m_top_module(self, dotted_name: str) -> str:
        """Return the module of the deck that a dotted name belongs to (one per DSP node)."""
        try:
            depth = 3 if dotted_name.startswith("src.dsp_nodes.") else 2
            return ".".join(dotted_name.split(".")[:depth])
        except Exception:
            raise
        finally:
            pass

    def __m_collect_imports(self, tree: ast.Module) -> tuple[tuple[str, ...], frozenset[str]]:
        """Extract imported symbol names and top-level src/tools module targets."""
        symbols: list[str] = []
        mods: set[str] = set()
        try:
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    if node.module.startswith(("src", "tools", "main")):
                        mods.add(self.__m_top_module(node.module))
                    symbols.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.startswith(("src", "tools", "main")):
                            mods.add(self.__m_top_module(alias.name))
            return tuple(symbols), frozenset(mods)
        except Exception:
            raise
        finally:
            pass

    def __m_format_signature(self, func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
        """Render the method signature with every argument, its type and its default."""
        try:
            return_annotation = (
                ast.unparse(func_node.returns) if func_node.returns is not None else "Any"
            )
            return f"({ast.unparse(func_node.args)}) -> {return_annotation}"
        except Exception:
            raise
        finally:
            pass

    def __m_is_overload(self, func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
        """True for a typing-only @overload line, which is not a method of its own."""
        try:
            decorators = {ast.unparse(decorator) for decorator in func_node.decorator_list}
            return bool(decorators & {"overload", "typing.overload"})
        except Exception:
            raise
        finally:
            pass
