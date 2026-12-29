"""Builds the data of the module map from the scanned files."""

from tools.docs_extractor.extractor_constants import ExtractorConstants
from tools.docs_extractor.file_record import FileRecord


class ModuleBundleBuilder:
    """Sums up per module what it imports and which classes it holds."""

    def m_build(self, files: list[FileRecord]) -> dict[str, object]:
        """Return the columns of the map, the layer order and every module by name."""
        try:
            imports: dict[str, set[str]] = {}
            class_ids: dict[str, list[str]] = {}
            class_counts: dict[str, int] = {}
            for file in files:
                imports.setdefault(file.m_module, set()).update(file.m_imported_modules)
                own_ids = class_ids.setdefault(file.m_module, [])
                own_ids.extend(record.m_class_id for record in file.m_classes)
                known = class_counts.get(file.m_module, 0)
                class_counts[file.m_module] = known + sum(rec.m_is_class for rec in file.m_classes)
            modules: list[dict[str, object]] = []
            for module in sorted(imports):
                layer, column = ExtractorConstants.s_ClassifyLayer(module)
                modules.append(
                    {
                        "module": module,
                        "layer": layer,
                        "column": column,
                        "inputs": sorted(imports[module] - {module}),
                        "class_ids": class_ids[module],
                        "class_count": class_counts[module],
                    }
                )
            return {
                "columns": [title for title, _packages in ExtractorConstants.MODULE_COLUMNS],
                "layer_order": ExtractorConstants.s_LayerOrder(),
                "modules": modules,
            }
        except Exception as exc:
            raise RuntimeError(f"Cannot sum up the modules: {exc}") from exc
        finally:
            pass
