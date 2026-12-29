"""Writes and verifies compact JSON bundles under docs/deck_data/ and cfg/."""

import json
from pathlib import Path

from tools.docs_extractor.class_edge_builder import ClassEdgeBuilder
from tools.docs_extractor.class_record import ClassRecord
from tools.docs_extractor.extractor_constants import ExtractorConstants
from tools.docs_extractor.file_record import FileRecord
from tools.docs_extractor.module_bundle_builder import ModuleBundleBuilder
from tools.docs_extractor.uml_bundle_packer import UmlBundlePacker


class DeckBundleWriter:
    """Serializes AST, CFG, and plan JSON files deterministically and checks drift."""

    def __init__(self, repo_root: Path) -> None:
        """Bind output directory under repo root."""
        try:
            root = repo_root.resolve()
            self.__m_out_dir: Path = root / ExtractorConstants.DECK_DATA_REL
            self.__m_cfg_dir: Path = self.__m_out_dir / ExtractorConstants.CFG_SUBDIR
        except Exception:
            raise
        finally:
            pass

    def m_write_all(
        self,
        files: list[FileRecord],
        plan_data: dict[str, object],
    ) -> bool:
        """Write uml, modules, lazy cfg chunks, phases, milestones, and metadata JSON."""
        try:
            self.__m_cfg_dir.mkdir(parents=True, exist_ok=True)
            texts = self.__m_ast_files(files) | self.__m_plan_files(plan_data, files)
            for target, text in texts.items():
                self.__m_write_text(target, text)
            return True
        except Exception as exc:
            raise RuntimeError(f"Failed writing deck bundles: {exc}") from exc
        finally:
            pass

    def m_remove_stale_cfg(self, files: list[FileRecord]) -> int:
        """Delete the CFG files of classes that are gone and return how many files went."""
        try:
            expected_names = {f"{record.m_class_id}.json" for record in self.__m_classes(files)}
            stale = [
                path for path in self.__m_cfg_dir.glob("*.json") if path.name not in expected_names
            ]
            for old in stale:
                old.unlink()
            return len(stale)
        except Exception as exc:
            raise RuntimeError(f"Failed removing stale CFG files: {exc}") from exc
        finally:
            pass

    def m_verify_ast_sync(self, files: list[FileRecord]) -> list[str]:
        """Return list of out-of-sync files comparing the scanned files against docs/deck_data/."""
        drifts: list[str] = []
        try:
            texts = self.__m_ast_files(files)
            for target, text in texts.items():
                self.__m_compare_file(target, text, drifts)
            if self.__m_cfg_dir.is_dir():
                for existing in sorted(self.__m_cfg_dir.glob("*.json")):
                    if existing not in texts:
                        drifts.append(f"Stale CFG file: {existing.name}")
            drifts.extend(self.__m_unlayered_modules(files))
            return drifts
        except Exception as exc:
            return [f"Verification error: {exc}"]
        finally:
            pass

    def m_verify_plan_sync(
        self,
        plan_data: dict[str, object],
        files: list[FileRecord],
    ) -> list[str]:
        """Return drift entries when phases, milestones or metadata JSON differ from live data."""
        drifts: list[str] = []
        try:
            for target, text in self.__m_plan_files(plan_data, files).items():
                self.__m_compare_file(target, text, drifts)
            return drifts
        except Exception as exc:
            return [f"Plan verification error: {exc}"]
        finally:
            pass

    def __m_unlayered_modules(self, files: list[FileRecord]) -> list[str]:
        """Return one entry per module whose package has no layer in the extractor constants."""
        try:
            return [
                f"No layer for package: {module} (see MODULE_COLUMNS)"
                for module in sorted({file.m_module for file in files})
                if ExtractorConstants.s_ClassifyLayer(module)[1] < 0
            ]
        except Exception:
            raise
        finally:
            pass

    def __m_classes(self, files: list[FileRecord]) -> list[ClassRecord]:
        """Return the classes of all files in their order."""
        try:
            return [record for file in files for record in file.m_classes]
        except Exception:
            raise
        finally:
            pass

    def __m_ast_files(self, files: list[FileRecord]) -> dict[Path, str]:
        """Return every file that is made from the sources, with its text."""
        try:
            out_dir = self.__m_out_dir
            classes = self.__m_classes(files)
            payloads = {
                out_dir / ExtractorConstants.UML_BUNDLE_FILE: UmlBundlePacker().m_pack(classes),
                out_dir / ExtractorConstants.MODULES_BUNDLE_FILE: ModuleBundleBuilder().m_build(
                    files
                ),
            }
            for record in classes:
                payloads[self.__m_cfg_dir / f"{record.m_class_id}.json"] = {
                    "class_id": record.m_class_id,
                    "class_name": record.m_name,
                    "file": record.m_file,
                    "methods": {method.m_name: method.m_graph for method in record.m_methods},
                }
            return {target: self.__m_serialize(payload) for target, payload in payloads.items()}
        except Exception:
            raise
        finally:
            pass

    def __m_plan_files(
        self,
        plan_data: dict[str, object],
        files: list[FileRecord],
    ) -> dict[Path, str]:
        """Return every file that is made from the roadmap, with its text."""
        try:
            out_dir = self.__m_out_dir
            payloads = {
                out_dir / ExtractorConstants.PHASES_FILE: plan_data["phases"],
                out_dir / ExtractorConstants.MILESTONES_FILE: plan_data["milestones"],
                out_dir / ExtractorConstants.METADATA_FILE: self.__m_build_metadata(
                    files, plan_data
                ),
            }
            return {target: self.__m_serialize(payload) for target, payload in payloads.items()}
        except Exception:
            raise
        finally:
            pass

    def __m_build_metadata(
        self,
        files: list[FileRecord],
        plan_data: dict[str, object],
    ) -> dict[str, object]:
        """Merge plan metadata with class/edge/module counts from the scanned files."""
        try:
            raw_meta = plan_data["metadata"]
            meta = dict(raw_meta) if isinstance(raw_meta, dict) else {}
            classes = self.__m_classes(files)
            meta["class_count"] = len(classes)
            meta["edge_count"] = len(ClassEdgeBuilder().m_build(classes))
            meta["module_count"] = len({file.m_module for file in files})
            return meta
        except Exception:
            raise
        finally:
            pass

    def __m_serialize(self, payload: object) -> str:
        """Render compact deterministic JSON text with its final line break."""
        try:
            text = json.dumps(payload, separators=(",", ":"), sort_keys=False, ensure_ascii=False)
            return text + "\n"
        except Exception:
            raise
        finally:
            pass

    def __m_write_text(self, target: Path, text: str) -> bool:
        """Write the file only if missing or changed to minimize churn."""
        try:
            if target.is_file() and target.read_text(encoding="utf-8") == text:
                return True
            target.write_text(text, encoding="utf-8")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_compare_file(self, target: Path, expected: str, drifts: list[str]) -> bool:
        """Append path to drifts if target is missing or differs from the expected text."""
        try:
            if not target.is_file():
                drifts.append(f"Missing bundle: {target.name}")
                return False
            if target.read_text(encoding="utf-8") != expected:
                drifts.append(f"Out of sync: {target.name}")
                return False
            return True
        except Exception:
            drifts.append(f"Unreadable bundle: {target.name}")
            return False
        finally:
            pass
