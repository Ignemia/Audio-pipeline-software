"""The figures of the noise removal in the telemetry are current without a page that asks."""

from src.app.denoise_node_lookup import DenoiseNodeLookup
from src.app.denoise_status_publisher import DenoiseStatusPublisher
from src.dsp_core import DenoiseStatusKeys
from src.dsp_graph import AudioGraphService
from src.dsp_nodes.denoise import DenoiseTelemetryKeys
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory


class TestDenoiseStatusPublisher:
    """One step is called by hand; nothing waits for the thread."""

    def test_a_step_publishes_what_runs_now(self) -> None:
        """Engine, device and timing reach the telemetry of the live node."""
        try:
            node = DenoiseHarness.s_Make(FakeDenoiseEngineFactory(FakeDenoiseEngine(gain=0.1)))
            graph = AudioGraphService()
            assert graph.m_register_node(node).m_is_ok()
            DenoiseHarness.s_Run(node, DenoiseHarness.s_Tone(1.0), 480)
            telemetry = node.m_get_telemetry()
            engine_metric = f"{DenoiseTelemetryKeys.PREFIX}{DenoiseStatusKeys.ENGINE}"
            infer_ms_metric = f"{DenoiseTelemetryKeys.PREFIX}{DenoiseStatusKeys.INFER_MS}"
            assert engine_metric not in telemetry.m_to_dict()["custom_metrics"]

            assert DenoiseStatusPublisher(DenoiseNodeLookup(graph)).m_publish()
            status = node.m_get_denoise_status()
            metrics = telemetry.m_to_dict()["custom_metrics"]
            assert metrics[engine_metric] == status.m_engine == "dpdfnet8"
            assert metrics[infer_ms_metric] == status.m_infer_ms > 0.0
        except Exception:
            raise
        finally:
            pass

    def test_without_the_node_nothing_is_published(self) -> None:
        """A chain without noise removal is no fault."""
        try:
            nodes = DenoiseNodeLookup(AudioGraphService())
            assert DenoiseStatusPublisher(nodes).m_publish() is False
        except Exception:
            raise
        finally:
            pass

    def test_the_thread_starts_and_ends(self) -> None:
        """The app stops it with its other parts."""
        publisher = DenoiseStatusPublisher(DenoiseNodeLookup(AudioGraphService()))
        try:
            assert publisher.m_start().m_is_ok()
        except Exception:
            raise
        finally:
            assert publisher.m_stop().m_is_ok()
