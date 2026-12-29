"""DummyGainNode: the gain that tests set is the gain that they hear."""

import numpy as np

from tests.support.dummy_gain_node import DummyGainNode


class TestDummyGainNode:
    """The stand-in node must not replace a gain with its default."""

    def test_a_gain_of_zero_mutes(self) -> None:
        """0.0 is a value of its own, not a missing one."""
        try:
            node = DummyGainNode(default_gain=0.0)
            out = node.m_process(np.full(16, 0.5, dtype=np.float32))
            np.testing.assert_array_equal(out, np.zeros(16, dtype=np.float32))
        except Exception:
            raise
        finally:
            pass
