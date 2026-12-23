"""Smoke: the AI Denoise node inside a chain, with and without a model."""

from typing import Any

import numpy as np
import pytest

from src.dsp_core import NodeIds, NodeImplementationStatus, NodeRegistry
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from src.dsp_nodes.denoise import DenoiseNode
from src.dsp_nodes.highpass import HighPassFilterNode
from src.dsp_nodes.limiter import PeakLimiterNode
from tests.smoke.smoke_constants import SmokeConstants
from tests.smoke.smoke_signals import SmokeSignals
from tests.smoke.utils import Smoke_Rms_Db, Smoke_Run_Blocks
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory

pytestmark = pytest.mark.smoke


class TestSmokeDenoise:
    """Finite, bounded and audible on real voice."""

    @staticmethod
    def c_Chain(denoise: Any) -> np.ndarray:
        """Run high-pass, denoise and limiter over the vocal sample."""
        try:
            clip = SmokeSignals.s_Vocal()
            for node in (
                HighPassFilterNode(sample_rate=SmokeConstants.RATE),
                denoise,
                PeakLimiterNode(sample_rate=SmokeConstants.RATE),
            ):
                clip = Smoke_Run_Blocks(node, clip)
            assert np.isfinite(clip).all()
            assert float(np.max(np.abs(clip))) <= SmokeConstants.PEAK_LIMIT
            return clip
        except Exception:
            raise
        finally:
            pass

    def test_node_in_chain(self) -> None:
        """A neutral engine keeps the level; without a model the voice still gets through."""
        try:
            with_model = self.c_Chain(
                DenoiseHarness.s_Make(FakeDenoiseEngineFactory(FakeDenoiseEngine()))
            )
            without = self.c_Chain(DenoiseHarness.s_Make(FakeDenoiseEngineFactory(None)))
            settled = SmokeConstants.RATE
            assert Smoke_Rms_Db(without) > -60.0
            assert abs(Smoke_Rms_Db(with_model[settled:]) - Smoke_Rms_Db(without[settled:])) < 1.5
        except Exception:
            raise
        finally:
            pass

    def test_catalog_builds_the_real_node(self) -> None:
        """The stub is gone from the default catalog."""
        try:
            registry = NodeRegistry()
            assert DefaultNodeCatalog.s_RegisterAll(registry).m_is_ok()
            listed = registry.m_list_meta()
            meta = next(item for item in listed if item.m_node_id == NodeIds.DENOISE)
            assert meta.m_implementation_status == NodeImplementationStatus.IMPLEMENTED
            built = registry.m_create(NodeIds.DENOISE, SmokeConstants.RATE).m_get_data()
            assert isinstance(built, DenoiseNode)
        except Exception:
            raise
        finally:
            pass
