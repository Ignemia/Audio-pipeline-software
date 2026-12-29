"""Scans Python source trees via AST to emit interned UML, Module I/O, and CFG data."""

import ast
from pathlib import Path

from tools.docs_extractor.cfg_builder import CfgBuilder
from tools.docs_extractor.enums import ClassEdgeKind
from tools.docs_extractor.extractor_constants import ExtractorConstants
from tools.docs_extractor.string_interner import StringInterner


class PythonAstScanner:
    """Extracts class graphs, module dependencies/I/O, and function CFGs."""

    def __init__(self, repo_root: Path) -> None:
        """Bind repository root and initialize CFG builder."""
        try:
            self.__m_repo_root: Path = repo_root.resolve()
            self.__m_cfg_builder: CfgBuilder = CfgBuilder()
        except Exception:
            raise
        finally:
            pass

    def m_scan(self) -> dict[str, object]:
        """Scan configured roots and return uml_bundle, modules_bundle, and cfg_by_cls."""
        try:
            strings = StringInterner()
            py_files = self.__m_collect_python_files()
            class_records: list[dict[str, object]] = []
            cfg_by_cls: dict[int, dict[str, object]] = {}
            cls_id_by_name: dict[str, int] = {}
            module_imports: dict[str, set[str]] = {}
            module_classes: dict[str, list[int]] = {}
            file_imports_by_cls: dict[int, list[str]] = {}

            for py_path in py_files:
                self.__m_parse_file(
                    py_path,
                    strings,
                    class_records,
                    cfg_by_cls,
                    cls_id_by_name,
                    module_imports,
                    module_classes,
                    file_imports_by_cls,
                )

            edges = self.__m_build_class_edges(
                strings, class_records, cls_id_by_name, file_imports_by_cls
            )
            mod_bundle = self.__m_build_modules_bundle(module_imports, module_classes)
            # Field order of a packed class, read by position in the page (deckLoader.ts):
            # id, name, module, file, line, docstring, bases, methods. The *_idx fields and the
            # bases are positions in the string table; a method is [name, signature, doc].
            classes_packed = [
                [
                    r["id"],
                    r["name_idx"],
                    r["mod_idx"],
                    r["file_idx"],
                    r["line"],
                    r["doc_idx"],
                    r["bases_idx"],
                    r["methods"],
                ]
                for r in class_records
            ]
            uml_bundle: dict[str, object] = {
                "strings": strings.m_values(),
                "classes": classes_packed,
                "edges": edges,
            }
            return {
                "uml_bundle": uml_bundle,
                "modules_bundle": mod_bundle,
                "cfg_by_cls": cfg_by_cls,
            }
        except Exception as exc:
            raise RuntimeError(f"Python AST scan failed: {exc}") from exc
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

    def __m_parse_file(
        self,
        py_path: Path,
        strings: StringInterner,
        class_records: list[dict[str, object]],
        cfg_by_cls: dict[int, dict[str, object]],
        cls_id_by_name: dict[str, int],
        module_imports: dict[str, set[str]],
        module_classes: dict[str, list[int]],
        file_imports_by_cls: dict[int, list[str]],
    ) -> bool:
        """Parse one Python file and populate class, module, and CFG tables."""
        try:
            rel = py_path.relative_to(self.__m_repo_root).as_posix()
            mod_name = self.__m_module_name_from_rel(rel)
            top_mod = self.__m_top_module(mod_name)

            tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=rel)
            imported_syms, imported_mods = self.__m_collect_imports(tree)
            module_imports.setdefault(top_mod, set()).update(imported_mods)
            module_classes.setdefault(top_mod, [])

            for node in tree.body:
                if not isinstance(node, ast.ClassDef):
                    continue
                cls_id = len(class_records)
                cls_id_by_name[node.name] = cls_id
                file_imports_by_cls[cls_id] = imported_syms
                module_classes[top_mod].append(cls_id)

                bases_raw = [ast.unparse(b) for b in node.bases]
                bases = [strings.m_intern(base_text) for base_text in bases_raw]
                doc = ast.get_docstring(node) or ""
                methods_meta: list[list[object]] = []
                cfgs: dict[str, object] = {}

                for item in node.body:
                    if not isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        continue
                    if self.__m_is_overload(item):
                        continue
                    for name, function_node, graph in self.__m_cfg_builder.m_build_all(item):
                        sig = self.__m_format_signature(function_node)
                        summary = (ast.get_docstring(function_node) or "").split("\n", 1)[0]
                        methods_meta.append(
                            [strings.m_intern(text) for text in (name, sig, summary)]
                        )
                        cfgs[name] = graph

                class_records.append(
                    {
                        "id": cls_id,
                        "name_idx": strings.m_intern(node.name),
                        "mod_idx": strings.m_intern(top_mod),
                        "file_idx": strings.m_intern(rel),
                        "line": node.lineno,
                        "doc_idx": strings.m_intern(doc.splitlines()[0] if doc else ""),
                        "bases_raw": bases_raw,
                        "bases_idx": bases,
                        "methods": methods_meta,
                    }
                )
                cfg_by_cls[cls_id] = {
                    "class_id": cls_id,
                    "class_name": node.name,
                    "file": rel,
                    "methods": cfgs,
                }
            return True
        except Exception as exc:
            raise RuntimeError(f"Failed parsing {py_path}: {exc}") from exc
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
            return rel
        finally:
            pass

    def __m_top_module(self, dotted_name: str) -> str:
        """Return the module of the deck that a dotted name belongs to (one per DSP node)."""
        try:
            depth = 3 if dotted_name.startswith("src.dsp_nodes.") else 2
            return ".".join(dotted_name.split(".")[:depth])
        except Exception:
            return dotted_name
        finally:
            pass

    def __m_collect_imports(self, tree: ast.Module) -> tuple[list[str], set[str]]:
        """Extract imported symbol names and top-level src/tools module targets."""
        symbols: list[str] = []
        mods: set[str] = set()
        try:
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    if node.module.startswith(("src", "tools", "main")):
                        mods.add(self.__m_top_module(node.module))
                    for alias in node.names:
                        symbols.append(alias.name)
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.startswith(("src", "tools", "main")):
                            mods.add(self.__m_top_module(alias.name))
            return symbols, mods
        except Exception:
            return [], set()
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
            return "()"
        finally:
            pass

    def __m_is_overload(self, func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
        """True for a typing-only @overload line, which is not a method of its own."""
        try:
            decorators = {ast.unparse(decorator) for decorator in func_node.decorator_list}
            return bool(decorators & {"overload", "typing.overload"})
        except Exception:
            return False
        finally:
            pass

    def __m_build_class_edges(
        self,
        strings: StringInterner,
        class_records: list[dict[str, object]],
        cls_id_by_name: dict[str, int],
        file_imports_by_cls: dict[int, list[str]],
    ) -> list[list[int]]:
        """Build deduplicated inheritance and import-uses class edges."""
        edges: list[list[int]] = []
        seen: set[tuple[int, int, int]] = set()
        inherits_idx = strings.m_intern(ClassEdgeKind.INHERITS)
        uses_idx = strings.m_intern(ClassEdgeKind.USES)
        try:
            for rec in class_records:
                src_id = int(str(rec["id"]))
                bases_raw = rec.get("bases_raw")
                if isinstance(bases_raw, list):
                    for base_name in bases_raw:
                        target_id = cls_id_by_name.get(str(base_name))
                        if target_id is not None and target_id != src_id:
                            key = (src_id, target_id, inherits_idx)
                            if key not in seen:
                                seen.add(key)
                                edges.append([src_id, target_id, inherits_idx])
                for sym in file_imports_by_cls.get(src_id, []):
                    target_id = cls_id_by_name.get(sym)
                    if target_id is not None and target_id != src_id:
                        key = (src_id, target_id, uses_idx)
                        if key not in seen:
                            seen.add(key)
                            edges.append([src_id, target_id, uses_idx])
            return edges
        except Exception:
            raise
        finally:
            pass

    def __m_build_modules_bundle(
        self,
        module_imports: dict[str, set[str]],
        module_classes: dict[str, list[int]],
    ) -> dict[str, object]:
        """Build per-module input dependencies and class list."""
        mod_list: list[dict[str, object]] = []
        try:
            for mod in sorted(module_classes.keys()):
                layer, column = ExtractorConstants.s_ClassifyLayer(mod)
                mod_list.append(
                    {
                        "module": mod,
                        "layer": layer,
                        "column": column,
                        "inputs": sorted(
                            target
                            for target in module_imports.get(mod, set())
                            if target != mod
                        ),
                        "class_ids": module_classes[mod],
                    }
                )
            return {
                "columns": [title for title, _packages in ExtractorConstants.MODULE_COLUMNS],
                "layer_order": ExtractorConstants.s_LayerOrder(),
                "modules": mod_list,
            }
        except Exception:
            raise
        finally:
            pass
