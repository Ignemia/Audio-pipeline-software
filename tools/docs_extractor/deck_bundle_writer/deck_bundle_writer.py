"""Writes and verifies compact JSON bundles under docs/deck_data/ and cfg/."""

import json
from pathlib import Path

from tools.docs_extractor.extractor_constants import ExtractorConstants


class DeckBundleWriter:
    """Serializes AST, CFG, and plan JSON files deterministically and checks drift."""

    def __init__(self, repo_root: Path | None = None) -> None:
        """Bind output directory under repo root."""
        try:
            root = (
                repo_root.resolve()
                if repo_root is not None
                else Path(__file__).resolve().parents[3]
            )
            self.__m_out_dir: Path = root / ExtractorConstants.DECK_DATA_REL
            self.__m_cfg_dir: Path = self.__m_out_dir / ExtractorConstants.CFG_SUBDIR
        except Exception:
            raise
        finally:
            pass

    def m_write_all(
        self,
        ast_data: dict[str, object],
        plan_data: dict[str, object],
    ) -> bool:
        """Write uml, modules, lazy cfg chunks, phases, milestones, and metadata JSON."""
        try:
            self.__m_out_dir.mkdir(parents=True, exist_ok=True)
            self.__m_cfg_dir.mkdir(parents=True, exist_ok=True)

            self.__m_write_json(
                self.__m_out_dir / ExtractorConstants.UML_BUNDLE_FILE,
                ast_data["uml_bundle"],
            )
            self.__m_write_json(
                self.__m_out_dir / ExtractorConstants.MODULES_BUNDLE_FILE,
                ast_data["modules_bundle"],
            )
            self.__m_write_json(
                self.__m_out_dir / ExtractorConstants.PHASES_FILE,
                plan_data["phases"],
            )
            self.__m_write_json(
                self.__m_out_dir / ExtractorConstants.MILESTONES_FILE,
                plan_data["milestones"],
            )
            meta = self.__m_build_metadata(ast_data, plan_data)
            self.__m_write_json(self.__m_out_dir / ExtractorConstants.METADATA_FILE, meta)

            cfg_raw = ast_data["cfg_by_cls"]
            cfg_by_cls = cfg_raw if isinstance(cfg_raw, dict) else {}
            for cls_id, cfg_doc in cfg_by_cls.items():
                self.__m_write_json(self.__m_cfg_dir / f"{cls_id}.json", cfg_doc)
            return True
        except Exception as exc:
            raise RuntimeError(f"Failed writing deck bundles: {exc}") from exc
        finally:
            pass

    def m_remove_stale_cfg(self, ast_data: dict[str, object]) -> int:
        """Delete the CFG files of classes that are gone and return how many files went."""
        try:
            cfg_raw = ast_data["cfg_by_cls"]
            cfg_by_cls = cfg_raw if isinstance(cfg_raw, dict) else {}
            expected_names = {f"{cls_id}.json" for cls_id in cfg_by_cls}
            stale = [p for p in self.__m_cfg_dir.glob("*.json") if p.name not in expected_names]
            for old in stale:
                old.unlink()
            return len(stale)
        except Exception as exc:
            raise RuntimeError(f"Failed removing stale CFG files: {exc}") from exc
        finally:
            pass

    def m_verify_ast_sync(self, ast_data: dict[str, object]) -> list[str]:
        """Return list of out-of-sync files comparing live AST data against docs/deck_data/."""
        drifts: list[str] = []
        try:
            self.__m_compare_file(
                self.__m_out_dir / ExtractorConstants.UML_BUNDLE_FILE,
                ast_data["uml_bundle"],
                drifts,
            )
            self.__m_compare_file(
                self.__m_out_dir / ExtractorConstants.MODULES_BUNDLE_FILE,
                ast_data["modules_bundle"],
                drifts,
            )
            cfg_raw = ast_data["cfg_by_cls"]
            cfg_by_cls = cfg_raw if isinstance(cfg_raw, dict) else {}
            expected_names: set[str] = set()
            for cls_id, cfg_doc in cfg_by_cls.items():
                fname = f"{cls_id}.json"
                expected_names.add(fname)
                self.__m_compare_file(self.__m_cfg_dir / fname, cfg_doc, drifts)
            if self.__m_cfg_dir.is_dir():
                for existing in sorted(self.__m_cfg_dir.glob("*.json")):
                    if existing.name not in expected_names:
                        drifts.append(f"Stale CFG file: {existing.name}")
            return drifts
        except Exception as exc:
            return [f"Verification error: {exc}"]
        finally:
            pass

    def m_verify_plan_sync(
        self,
        plan_data: dict[str, object],
        ast_data: dict[str, object],
    ) -> list[str]:
        """Return drift entries when phases, milestones or metadata JSON differ from live data."""
        drifts: list[str] = []
        try:
            self.__m_compare_file(
                self.__m_out_dir / ExtractorConstants.PHASES_FILE,
                plan_data.get("phases", []),
                drifts,
            )
            self.__m_compare_file(
                self.__m_out_dir / ExtractorConstants.MILESTONES_FILE,
                plan_data.get("milestones", []),
                drifts,
            )
            self.__m_compare_file(
                self.__m_out_dir / ExtractorConstants.METADATA_FILE,
                self.__m_build_metadata(ast_data, plan_data),
                drifts,
            )
            return drifts
        except Exception as exc:
            return [f"Plan verification error: {exc}"]
        finally:
            pass

    def __m_build_metadata(
        self,
        ast_data: dict[str, object],
        plan_data: dict[str, object],
    ) -> dict[str, object]:
        """Merge plan metadata with class/edge/module counts from the AST data."""
        meta: dict[str, object] = {}
        try:
            uml = ast_data["uml_bundle"]
            mods = ast_data["modules_bundle"]
            raw_meta = plan_data["metadata"]
            meta = dict(raw_meta) if isinstance(raw_meta, dict) else {}
            if isinstance(uml, dict) and isinstance(uml.get("classes"), list):
                meta["class_count"] = len(uml["classes"])
            if isinstance(uml, dict) and isinstance(uml.get("edges"), list):
                meta["edge_count"] = len(uml["edges"])
            if isinstance(mods, dict) and isinstance(mods.get("modules"), list):
                meta["module_count"] = len(mods["modules"])
            return meta
        except Exception:
            raise
        finally:
            pass

    def __m_serialize(self, payload: object) -> str:
        """Render compact deterministic JSON text."""
        try:
            return json.dumps(payload, separators=(",", ":"), sort_keys=False, ensure_ascii=False)
        except Exception:
            raise
        finally:
            pass

    def __m_write_json(self, target: Path, payload: object) -> bool:
        """Write JSON only if missing or changed to minimize churn."""
        try:
            text = self.__m_serialize(payload) + "\n"
            if target.is_file() and target.read_text(encoding="utf-8") == text:
                return True
            target.write_text(text, encoding="utf-8")
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_compare_file(self, target: Path, payload: object, drifts: list[str]) -> bool:
        """Append path to drifts if target is missing or differs from payload."""
        try:
            expected = self.__m_serialize(payload) + "\n"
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
