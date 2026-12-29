"""Fixtures of the integration tests: the chain needs no model file and no fast computer."""

from collections.abc import Iterator

import pytest

from src.dsp_nodes.denoise import DenoiseSpeedCheck
from src.dsp_nodes.denoise.denoise_engine_qualifier import denoise_engine_qualifier
from src.dsp_nodes.denoise.denoise_node import denoise_node
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory


@pytest.fixture(autouse=True)
def Remove_Noise_Without_Model(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Every AI Denoise node built here, also by the CLI, gets its own model-free engine.

    The real models are not in git, and the timed speed check may refuse them on a busy computer.
    """

    def build() -> FakeDenoiseEngineFactory:
        """Return a planner and factory with a new engine, so two nodes never share a stream."""
        try:
            return FakeDenoiseEngineFactory(FakeDenoiseEngine())
        except Exception:
            raise
        finally:
            pass

    def check_speed() -> DenoiseSpeedCheck:
        """Return the speed check without its real-time pace."""
        try:
            return DenoiseSpeedCheck(is_paced=False)
        except Exception:
            raise
        finally:
            pass

    try:
        monkeypatch.setattr(denoise_node, "DenoiseEngineFactory", build)
        monkeypatch.setattr(denoise_node, "DenoiseEnginePlanner", build)
        monkeypatch.setattr(denoise_engine_qualifier, "DenoiseSpeedCheck", check_speed)
        yield
    except Exception:
        raise
    finally:
        pass
