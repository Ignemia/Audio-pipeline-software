"""Allowed-import table for the DSP libraries (refactor stage S3.4)."""


class DependencyRules:
    """Which library may import which, plus node-package sibling rules."""

    CORE: str = "src.dsp_core"
    COMMON: str = "src.common"
    WIN32: str = "src.win32"
    MATH: str = "src.dsp_math"
    NODES: str = "src.dsp_nodes"
    GRAPH: str = "src.dsp_graph"
    CLI: str = "src.dsp_cli"
    ALLOWED: dict = {
        "src.dsp_core": frozenset(),
        "src.common": frozenset({"src.dsp_core"}),
        "src.win32": frozenset({"src.dsp_core"}),
        "src.dsp_math": frozenset({"src.dsp_core"}),
        "src.dsp_output_controls": frozenset({"src.dsp_core", "src.dsp_math"}),
        # No dsp_math: the Inworld process loads this library and has no SciPy.
        "src.dsp_inference": frozenset({"src.dsp_core", "src.common", "src.win32"}),
        "src.dsp_nodes": frozenset(
            {
                "src.dsp_core",
                "src.dsp_math",
                "src.dsp_output_controls",
                "src.dsp_inference",
                "src.common",
                "src.win32",
            }
        ),
        "src.dsp_graph": frozenset({"src.dsp_core", "src.dsp_math"}),
        "src.dsp_cli": frozenset({"src.dsp_core", "src.dsp_math", "src.dsp_nodes"}),
    }
    SHARED_NODE_PACKAGES: dict = {
        "mic_input": ("io_common",),
        "virtual_output": ("io_common",),
        "speech_gate": ("voice_gate_common",),
        "formant_vad": ("voice_gate_common",),
    }
    TOP_LEVEL_NODE_COMPOSITION: frozenset = frozenset(
        {
            "catalog_entry",
            "class_node_factory",
            "default_node_catalog",
        }
    )
    LIBRARY_DIRS: dict = {
        "src.dsp_core": "src/dsp_core",
        "src.common": "src/common",
        "src.win32": "src/win32",
        "src.dsp_math": "src/dsp_math",
        "src.dsp_output_controls": "src/dsp_output_controls",
        "src.dsp_inference": "src/dsp_inference",
        "src.dsp_nodes": "src/dsp_nodes",
        "src.dsp_graph": "src/dsp_graph",
        "src.dsp_cli": "src/dsp_cli",
    }
