"""Constants for AST/CFG extraction roots, output paths, and layer classification."""

from typing import ClassVar


class ExtractorConstants:
    """Configuration constants for AST, CFG, and plan extraction."""

    SCAN_DIRS: tuple[str, ...] = ("src", "tools")
    SCAN_FILES: tuple[str, ...] = ("main.py",)
    DECK_DATA_REL: str = "docs/deck_data"
    CFG_SUBDIR: str = "cfg"
    PLANS_SUBDIR: str = "plans"
    PLANS_INDEX_FILE: str = "index.json"
    PLAN_SCHEMA_VERSION: int = 1
    PYTHON_SUFFIX: str = ".py"
    # Finished plans that still name old classes, methods or tests. Take one out to see its errors
    # (docs_extractor --verify), correct it, and leave it out; no plan is added.
    PLANS_WITH_OLD_NAMES: frozenset[str] = frozenset(
        {
            "plans/m01.json",
            "plans/m02.json",
            "plans/m03.json",
            "plans/m04.json",
            "plans/m04_t4003.json",
            "plans/m05.json",
            "plans/m06.json",
            "plans/m06_t6001.json",
            "plans/m07.json",
            "plans/m08.json",
            "plans/m09.json",
            "plans/m10.json",
            "plans/m11.json",
            "plans/m11_t11002.json",
            "plans/m11_t11003.json",
            "plans/m12.json",
            "plans/m13.json",
            "plans/m13_t13001d.json",
            "plans/m13_t13003.json",
            "plans/m14.json",
            "plans/m16.json",
            "plans/m16_t16002.json",
            "plans/m16_t16003.json",
            "plans/m16_t16005.json",
            "plans/m21.json",
            "plans/m21_t21001a.json",
        }
    )
    UML_BUNDLE_FILE: str = "uml.bundle.json"
    MODULES_BUNDLE_FILE: str = "modules.bundle.json"
    PHASES_FILE: str = "phases.json"
    MILESTONES_FILE: str = "milestones.json"
    METADATA_FILE: str = "metadata.json"
    PLAN_MD_FILE: str = "POC_DEVELOPMENT_PLAN.md"
    MAX_REPORTED_DRIFTS: int = 20
    STATUS_PENDING_EMOJI: tuple[str, ...] = ("\u26aa",)
    STATUS_PROGRESS_EMOJI: tuple[str, ...] = ("\U0001f7e1",)
    STATUS_DONE_EMOJI: tuple[str, ...] = ("\U0001f7e2",)
    STATUS_PROGRESS_KEYWORDS: tuple[str, ...] = ("Partial", "Review", "In Progress")
    STATUS_DONE_KEYWORDS: tuple[str, ...] = ("Completed", "Implemented")

    FORMULA_SYMBOLS: ClassVar[tuple[tuple[str, str], ...]] = (
        ("\\leftrightarrow", "\u2194"),
        ("\\rightarrow", "\u2192"),
        ("\\to", "\u2192"),
        ("\\le", "\u2264"),
        ("\\tau", "\u03c4"),
        ("^\\circ", "\u00b0"),
        ("^1", "\u00b9"),
        ("^2", "\u00b2"),
    )

    # The columns of the module map from left to right, lower layers first, each with its
    # packages and their layer names. Both diagrams of the deck take their order from here.
    MODULE_COLUMNS: ClassVar[tuple[tuple[str, tuple[tuple[str, str], ...]], ...]] = (
        (
            "Shared / Foundation",
            (
                ("src", "Package Facts"),
                ("src.enums", "Package Facts"),
                ("src.version_constants", "Package Facts"),
                ("src.package_info_base", "Package Facts"),
                ("src.app_metadata", "Package Facts"),
                ("src.common", "General Helpers"),
                ("src.win32", "Windows Calls"),
                ("src.hardware", "Hardware"),
                ("src.mcp", "MCP Server"),
                ("src.scripting", "Scripting"),
            ),
        ),
        ("DSP Contracts", (("src.dsp_core", "DSP Contracts"),)),
        ("DSP Math", (("src.dsp_math", "DSP Math"),)),
        (
            "Output Controls & CLI",
            (("src.dsp_output_controls", "DSP Output Controls"), ("src.dsp_cli", "DSP CLI")),
        ),
        ("DSP Inference", (("src.dsp_inference", "DSP Inference"),)),
        ("DSP Nodes", (("src.dsp_nodes", "DSP Nodes"),)),
        ("DSP Graph", (("src.dsp_graph", "DSP Graph"),)),
        ("Configuration", (("src.config", "Configuration"),)),
        (
            "Audio, Telemetry & Diagnostics",
            (
                ("src.audio", "Audio Engine & I/O"),
                ("src.visualizer", "Telemetry & Visualizer"),
                ("src.diagnostics", "Diagnostics"),
            ),
        ),
        ("HTTP & Control API", (("src.api", "HTTP & Control API"),)),
        (
            "Launcher & Entry",
            (("src.app", "Application Launcher"), ("main", "Application Entry")),
        ),
        ("Developer Tooling", (("tools", "Developer Tooling"),)),
    )
    UNKNOWN_LAYER: str = "Other"
    # Layers that only plans name; they stand right of the packages in the plan diagram
    PLAN_ONLY_LAYERS: tuple[str, ...] = (
        "webapp",
        "labeling",
        "model_fetcher",
        "tools",
        "architecture",
        "tests",
    )

    @staticmethod
    def s_ClassifyLayer(module_name: str) -> tuple[str, int]:
        """Return the layer name and column of a module; an unknown package has column -1."""
        result: tuple[str, int] = (ExtractorConstants.UNKNOWN_LAYER, -1)
        try:
            parts = module_name.split(".")
            depth = 1 if parts[0] in ("tools", "main") else 2
            package = ".".join(parts[:depth])
            for column, (_title, packages) in enumerate(ExtractorConstants.MODULE_COLUMNS):
                for prefix, layer in packages:
                    if package == prefix:
                        result = (layer, column)
                        return result
            return result
        except Exception as exc:
            raise RuntimeError(f"No layer for '{module_name}': {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_LayerOrder() -> list[str]:
        """Return the short layer names of plans from left to right."""
        try:
            packages = [
                prefix.rsplit(".", 1)[-1]
                for _title, members in ExtractorConstants.MODULE_COLUMNS
                for prefix, _layer in members
                if prefix not in ("src", "tools")
            ]
            return [*packages, *ExtractorConstants.PLAN_ONLY_LAYERS]
        except Exception as exc:
            raise RuntimeError(f"No layer order: {exc}") from exc
        finally:
            pass
