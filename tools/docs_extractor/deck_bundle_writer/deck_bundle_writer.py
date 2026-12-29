"""Writes compact JSON bundles under docs/deck_data/ and checks the tracked ones."""

import json
from pathlib import Path

from tools.docs_extractor.class_record import ClassRecord
from tools.docs_extractor.extractor_constants import ExtractorConstants
from tools.docs_extractor.file_record import FileRecord
from tools.docs_extractor.module_bundle_builder import ModuleBundleBuilder
from tools.docs_extractor.plan_data import PlanData
from tools.docs_extractor.roadmap_bundle_builder import RoadmapBundleBuilder
from tools.docs_extractor.uml_bundle_packer import UmlBundlePacker


class DeckBundleWriter:
    """The diagrams and flowcharts are built where they are needed; the roadmap files are in git."""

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
        plan_data: PlanData,
    ) -> bool:
        """Write the generated bundles and the tracked phases and milestones JSON."""
        try:
            self.m_write_bundles(files, plan_data)
            for target, text in self.__m_plan_files(plan_data).items():
                self.__m_write_text(target, text)
            return True
        except Exception as exc:
            raise RuntimeError(f"Failed writing deck bundles: {exc}") from exc
        finally:
            pass

    def m_write_bundles(self, files: list[FileRecord], plan_data: PlanData) -> bool:
        """Write uml, modules, lazy cfg chunks and metadata JSON: everything git does not hold."""
        try:
            self.__m_cfg_dir.mkdir(parents=True, exist_ok=True)
            for target, text in self.__m_bundle_files(files, plan_data).items():
                self.__m_write_text(target, text)
            return True
        except Exception as exc:
            raise RuntimeError(f"Failed writing the generated bundles: {exc}") from exc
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

    def m_check_bundles(self, files: list[FileRecord], plan_data: PlanData) -> list[str]:
        """Generate every bundle without writing; return what the deck could not show."""
        try:
            self.__m_bundle_files(files, plan_data)
            if not files:
                return ["The scan found no source file"]
            return self.__m_unlayered_modules(files)
        except Exception as exc:
            return [f"The bundles cannot be generated: {exc}"]
        finally:
            pass

    def m_verify_plan_sync(
        self,
        plan_data: PlanData,
    ) -> list[str]:
        """Return drift entries when the phases or milestones JSON differ from the roadmap."""
        drifts: list[str] = []
        try:
            for target, text in self.__m_plan_files(plan_data).items():
                self.__m_compare_file(target, text, drifts)
            return drifts
        except Exception as exc:
            return [f"Plan verification error: {exc}"]
        finally:
            pass

    def __m_unlayered_modules(self, files: list[FileRecord]) -> list[str]:
        """Return one entry per module whose package has no layer in the extractor constants."""
        try:
            unlayered: list[str] = []
            for module in sorted({file.m_module for file in files}):
                _layer, column = ExtractorConstants.s_ClassifyLayer(module)
                if column < 0:
                    unlayered.append(f"No layer for package: {module} (see MODULE_COLUMNS)")
            return unlayered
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

    def __m_bundle_files(self, files: list[FileRecord], plan_data: PlanData) -> dict[Path, str]:
        """Return every generated file that git does not hold, with its text."""
        try:
            out_dir = self.__m_out_dir
            classes = self.__m_classes(files)
            roadmap = RoadmapBundleBuilder()
            uml = UmlBundlePacker().m_pack(classes)
            edges = uml["edges"]
            assert isinstance(edges, list)
            payloads = {
                out_dir / ExtractorConstants.UML_BUNDLE_FILE: uml,
                out_dir / ExtractorConstants.MODULES_BUNDLE_FILE: ModuleBundleBuilder().m_build(
                    files
                ),
                out_dir / ExtractorConstants.METADATA_FILE: {
                    "phase_count": len(roadmap.m_build_phases(plan_data)),
                    "milestone_count": len(roadmap.m_build_milestones(plan_data)),
                    "class_count": sum(record.m_is_class for record in classes),
                    "edge_count": len(edges),
                    "module_count": len({file.m_module for file in files}),
                },
            }
            for record in classes:
                payloads[self.__m_cfg_dir / f"{record.m_class_id}.json"] = {
                    "class_id": record.m_class_id,
                    "methods": {method.m_name: method.m_graph for method in record.m_methods},
                }
            return {target: self.__m_serialize(payload) for target, payload in payloads.items()}
        except Exception:
            raise
        finally:
            pass

    def __m_plan_files(
        self,
        plan_data: PlanData,
    ) -> dict[Path, str]:
        """Return every file that is made from the roadmap, with its text."""
        try:
            out_dir = self.__m_out_dir
            roadmap = RoadmapBundleBuilder()
            payloads = {
                out_dir / ExtractorConstants.PHASES_FILE: roadmap.m_build_phases(plan_data),
                out_dir / ExtractorConstants.MILESTONES_FILE: roadmap.m_build_milestones(plan_data),
            }
            return {target: self.__m_serialize(payload) for target, payload in payloads.items()}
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
