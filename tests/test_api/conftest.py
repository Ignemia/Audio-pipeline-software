"""Fixtures of the API tests: a running server for each test that asks for one."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.support.api_harness import ApiHarness


@pytest.fixture(name="api_harness")
def Serve_Default_App(tmp_path: Path) -> Iterator[ApiHarness]:
    """The app's server on the default settings, stopped after the test.

    A test names it before monkeypatch and logged_failures: the server then stops after
    the patches of the test are gone.
    """
    harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
    try:
        yield harness
    except Exception:
        raise
    finally:
        harness.m_shutdown()
