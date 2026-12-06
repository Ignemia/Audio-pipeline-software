"""Topologies used by PUT /api/settings schema-stamp API contract tests."""


class SchemaV4ApiConstants:
    """Topologies used by the stamp contract."""

    TRIMMED_NODES: tuple[str, ...] = ("input", "aec", "gate", "output")
    TRIMMED_EDGES: tuple[tuple[str, str], ...] = (
        ("input", "aec"),
        ("aec", "gate"),
        ("gate", "output"),
    )
    CHAINED_NODES: list[str] = ["input", "aec", "gate", "comp", "limiter", "output"]
