"""The import report names what really stood in the way."""

from unittest.mock import MagicMock

import pytest

from src.config.number_range_domain import NumberRangeDomain
from src.config.settings_graph_merger import SettingsGraphMerger


class TestUnclearImportReasons:
    """A failing check is no missing filter, and a single limit is named."""

    def test_a_failing_node_check_is_an_error(self) -> None:
        """It must not read as a filter that is not implemented."""
        try:
            policy = MagicMock()
            policy.m_is_node_id_usable.side_effect = ValueError("boom")
            merger = SettingsGraphMerger(MagicMock(), policy)
            with pytest.raises(RuntimeError, match="boom"):
                merger.m_is_node_usable("gate")
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("minimum", "maximum", "text"),
        [(1.0, None, "at least 1.0"), (None, 2.0, "at most 2.0"), (1.0, 2.0, "1.0 to 2.0")],
    )
    def test_the_limits_are_named(
        self, minimum: float | None, maximum: float | None, text: str
    ) -> None:
        """One limit is enough to be named."""
        try:
            domain = NumberRangeDomain(minimum, maximum, False, False)
            assert domain.m_describe_bounds() == text
        except Exception:
            raise
        finally:
            pass
