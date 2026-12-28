"""Scans Python source trees via AST to emit interned UML, Module I/O, and CFG data."""

import ast
from pathlib import Path

from tools.docs_extractor.cfg_builder import CfgBuilder
from tools.docs_extractor.extractor_constants import ExtractorConstants
from tools.docs_extractor.string_interner import StringInterner


class PythonAstScanner:
    """Extracts class graphs, module dependencies/I/O, and function CFGs."""

    def __init__(self, repo_root: Path | None = None) -> None:
        """Bind repository root and initialize CFG builder."""
        try:
            self.__m_repo_root: Path = (
                repo_root.resolve()
                if repo_root is not None
                else Path(__file__).resolve().parents[3]
            )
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
            mod_bundle = self.__m_build_modules_bundle(
                module_imports, module_classes, class_records
            )
            # Field order of a packed class, read by position in the page (deckLoader.ts):
            # id, name, module, file, line, docstring, bases, methods. The *_idx fields and the
            # bases are positions in the string table; a method is [name, signature, kind, doc].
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
                "version": 1,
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
            for d in ExtractorConstants.SCAN_DIRS:
                root = self.__m_repo_root / d
                if root.is_dir():
                    files.extend(
                        p
                        for p in sorted(root.rglob("*.py"))
                        if "__pycache__" not in p.parts
                    )
            for f in ExtractorConstants.SCAN_FILES:
                candidate = self.__m_repo_root / f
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
                    sig = self.__m_format_signature(item)
                    kind = self.__m_method_kind(item)
                    summary = (ast.get_docstring(item) or "").split("\n", 1)[0]
                    methods_meta.append(
                        [strings.m_intern(text) for text in (item.name, sig, kind, summary)]
                    )
                    cfgs[item.name] = self.__m_cfg_builder.m_build_cfg(item)

                class_records.append(
                    {
                        "id": cls_id,
                        "name": node.name,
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
        """Render clean typed method signature string."""
        try:
            arg_names = [arg.arg for arg in func_node.args.args]
            return_annotation = (
                ast.unparse(func_node.returns) if func_node.returns is not None else "Any"
            )
            return f"({', '.join(arg_names)}) -> {return_annotation}"
        except Exception:
            return "()"
        finally:
            pass

    def __m_method_kind(self, func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
        """Classify method prefix/decorator kind."""
        try:
            decorators = {ast.unparse(decorator) for decorator in func_node.decorator_list}
            if "staticmethod" in decorators:
                return "static"
            if "classmethod" in decorators:
                return "class"
            if func_node.name.startswith("__") and not func_node.name.endswith("__"):
                return "private"
            if func_node.name.startswith("__") and func_node.name.endswith("__"):
                return "dunder"
            return "member"
        except Exception:
            return "member"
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
        inherits_idx = strings.m_intern("inherits")
        uses_idx = strings.m_intern("uses")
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
        class_records: list[dict[str, object]],
    ) -> dict[str, object]:
        """Build per-module I/O dependency summary and class list."""
        mod_list: list[dict[str, object]] = []
        consumers: dict[str, set[str]] = {}
        try:
            for mod, targets in module_imports.items():
                for t in targets:
                    if t != mod:
                        consumers.setdefault(t, set()).add(mod)

            for mod in sorted(module_classes.keys()):
                cls_ids = module_classes[mod]
                in_deps = sorted(t for t in module_imports.get(mod, set()) if t != mod)
                out_deps = sorted(consumers.get(mod, set()))
                mod_list.append(
                    {
                        "module": mod,
                        "layer": ExtractorConstants.s_ClassifyLayer(mod),
                        "inputs": in_deps,
                        "outputs": out_deps,
                        "class_ids": cls_ids,
                        "class_names": [str(class_records[cid]["name"]) for cid in cls_ids],
                    }
                )
            return {"version": 1, "modules": mod_list}
        except Exception:
            raise
        finally:
            pass
