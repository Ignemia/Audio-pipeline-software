"""The window size of the settings document."""

from src.config import UiWindowSettings


class TestUiWindowSettings:
    """Current and old names of the window size."""

    def test_a_file_with_the_old_size_names_keeps_its_window_size(self) -> None:
        """'width' and 'height' are read from a file; an update does not take them."""
        try:
            old = UiWindowSettings.s_FromDict({"width": 1300, "height": 700}).m_get_data()
            assert old is not None
            assert (old.m_get_width(), old.m_get_height()) == (1300, 700)

            updated = old.m_with_updates({"width": 900, "height": 600}).m_get_data()
            assert updated is not None
            assert (updated.m_get_width(), updated.m_get_height()) == (1300, 700)
        except Exception:
            raise
        finally:
            pass
