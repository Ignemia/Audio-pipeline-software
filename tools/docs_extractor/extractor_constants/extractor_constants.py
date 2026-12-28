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
    UML_BUNDLE_FILE: str = "uml.bundle.json"
    MODULES_BUNDLE_FILE: str = "modules.bundle.json"
    PHASES_FILE: str = "phases.json"
    MILESTONES_FILE: str = "milestones.json"
    METADATA_FILE: str = "metadata.json"
    PLAN_MD_FILE: str = "POC_DEVELOPMENT_PLAN.md"
    MAX_LABEL_CHARS: int = 84
    MAX_REPORTED_DRIFTS: int = 20
    DECK_COPY_REL: str = "docs/plans/deck_data"
    STATUS_DONE: str = "done"
    STATUS_IN_PROGRESS: str = "in_progress"
    STATUS_PENDING: str = "pending"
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

    LAYER_MAP: ClassVar[dict[str, str]] = {
        "src.common": "General Helpers",
        "src.win32": "Windows Calls",
        "src.dsp_core": "DSP Contracts",
        "src.dsp_math": "DSP Math",
        "src.dsp_output_controls": "DSP Output Controls",
        "src.dsp_inference": "DSP Inference",
        "src.dsp_nodes": "DSP Nodes",
        "src.dsp_graph": "DSP Graph",
        "src.dsp_cli": "DSP CLI",
        "src.audio": "Audio Engine & I/O",
        "src.config": "Configuration",
        "src.visualizer": "Telemetry & Visualizer",
        "src.api": "HTTP & Control API",
        "src.app": "Application Launcher",
        "main": "Application Entry",
        "tools": "Developer Tooling",
    }

    @staticmethod
    def s_ClassifyLayer(module_name: str) -> str:
        """Return human-readable architecture layer for a Python module name."""
        result: str = "Other"
        try:
            for prefix, layer in ExtractorConstants.LAYER_MAP.items():
                if module_name == prefix or module_name.startswith(f"{prefix}."):
                    result = layer
                    return result
            return result
        except Exception:
            return "Other"
        finally:
            pass
