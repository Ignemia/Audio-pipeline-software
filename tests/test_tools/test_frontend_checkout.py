"""FrontendCheckout: a builder that hangs is not left running."""

import subprocess
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from tests.support.frontend_checkout import FrontendCheckout


class TestFrontendCheckout:
    """The test support itself must not leave a process behind."""

    def test_a_builder_that_does_not_end_is_killed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """It is killed, its output is collected and the error carries it."""
        try:
            checkout = FrontendCheckout(tmp_path / "checkout")
            builder = MagicMock()
            builder.communicate.side_effect = [
                subprocess.TimeoutExpired("builder", checkout.BUILD_TIMEOUT_S),
                ("half done", None),
            ]
            monkeypatch.setattr(checkout, "m_start", lambda *_targets: builder)
            with pytest.raises(RuntimeError, match="half done"):
                checkout.m_build()
            builder.kill.assert_called_once_with()
            assert builder.communicate.call_count == 2
        except Exception:
            raise
        finally:
            pass
