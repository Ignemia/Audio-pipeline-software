"""Unit tests for NodeIdNormalizer (refactor stage S3.4)."""

from src.common import NodeIdNormalizer


class TestNodeIdNormalizer:
    """DOM id handling."""

    def test_prefix_dash_and_whitespace(self) -> None:
        """Verify DOM prefix stripping, hyphen-to-underscore mapping, and trim."""
        try:
            assert NodeIdNormalizer.s_Normalize("node-anc-input") == "anc_input"
            assert NodeIdNormalizer.s_Normalize("  node-gate ") == "gate"
            assert NodeIdNormalizer.s_Normalize("hpf") == "hpf"
        except Exception:
            raise
        finally:
            pass
