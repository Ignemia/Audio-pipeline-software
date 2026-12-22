"""Allowed-import table for the DSP libraries (refactor stage S3.4)."""


class DependencyRules:
    """Which library may import which, plus node-package sibling rules."""

    CORE: str = "src.dsp_core"
    MATH: str = "src.dsp_math"
    NODES: str = "src.dsp_nodes"
    GRAPH: str = "src.dsp_graph"
    CLI: str = "src.dsp_cli"
    ALLOWED: dict = {
        "src.dsp_core": frozenset(),
        "src.dsp_math": frozenset({"src.dsp_core"}),
        "src.dsp_output_controls": frozenset({"src.dsp_core", "src.dsp_math"}),
        "src.dsp_inference": frozenset({"src.dsp_core", "src.dsp_math"}),
        "src.dsp_nodes": frozenset(
            {"src.dsp_core", "src.dsp_math", "src.dsp_output_controls", "src.dsp_inference"}
        ),
        "src.dsp_graph": frozenset({"src.dsp_core", "src.dsp_math"}),
        "src.dsp_cli": frozenset({"src.dsp_core", "src.dsp_math", "src.dsp_nodes"}),
    }
    SHARED_NODE_PACKAGES: dict = {
        "mic_input": ("io_common",),
        "virtual_output": ("io_common",),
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
        "src.dsp_math": "src/dsp_math",
        "src.dsp_output_controls": "src/dsp_output_controls",
        "src.dsp_inference": "src/dsp_inference",
        "src.dsp_nodes": "src/dsp_nodes",
        "src.dsp_graph": "src/dsp_graph",
        "src.dsp_cli": "src/dsp_cli",
    }
