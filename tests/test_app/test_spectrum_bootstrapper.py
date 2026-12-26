"""Tests for SpectrumBootstrapper: the spectrum listens to the given pipeline."""

import json
import time
from unittest.mock import MagicMock

import numpy as np

from src.api import SseClientChannel
from src.app import SpectrumBootstrapper
from src.app.application_launcher.utils import App_Read_Device_Facts
from src.dsp_graph import AudioGraphService, AudioPipelineService, GraphEdge
from tests.support.dummy_gain_node import DummyGainNode


class TestSpectrumBootstrapper:
    """M15 step S3 wiring (and the launcher helper moved out to make room for it)."""

    @staticmethod
    def c_Pipeline() -> AudioPipelineService:
        """Build input -> eq (gain 2) -> output."""
        try:
            graph = AudioGraphService()
            graph.m_register_node(DummyGainNode("input", "In", 1.0))
            graph.m_register_node(DummyGainNode("eq", "EQ", 2.0))
            graph.m_register_node(DummyGainNode("output", "Out", 1.0))
            graph.m_replace_edges([GraphEdge("input", "eq"), GraphEdge("eq", "output")])
            return AudioPipelineService(graph_service=graph, sample_rate=48000, buffer_size=480)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_ActiveMessage(pipeline: AudioPipelineService, channel: SseClientChannel) -> dict:
        """Play a 1 kHz tone until an active message with signal arrives."""
        try:
            rate = pipeline.m_sample_rate
            tone = (0.25 * np.sin(2.0 * np.pi * 1000.0 * np.arange(480) / rate)).astype(
                np.float32
            )
            deadline = time.monotonic() + 5.0
            while time.monotonic() < deadline:
                for _ in range(8):
                    pipeline.m_process_block(tone)
                frame = channel.m_pop(1.0).m_get_data()
                if frame is None:
                    continue
                message = json.loads(frame.decode("utf-8").split("data: ", 1)[1])
                if message["active"] and max(message["before_db"]) > -40.0:
                    return message
            raise AssertionError("No active spectrum message arrived")
        except Exception:
            raise
        finally:
            pass

    def test_stream_shows_both_sides_of_the_pipeline_at_its_current_rate(self) -> None:
        """A 6 dB stage at the eq id shows as after minus before; a rate change is followed."""
        pipeline = self.c_Pipeline()
        service = SpectrumBootstrapper.s_Build(pipeline)
        try:
            service.m_start()
            channel = service.m_open_client().m_get_data()
            assert channel is not None
            message = self.c_ActiveMessage(pipeline, channel)
            peak = int(np.argmax(message["before_db"]))
            gain_db = message["after_db"][peak] - message["before_db"][peak]
            assert abs(gain_db - 6.0) <= 0.2
            assert max(message["freqs_hz"]) > 10000.0
            assert pipeline.m_update_sample_rate(8000).m_is_ok()
            deadline = time.monotonic() + 5.0
            while max(message["freqs_hz"]) >= 4000.0 and time.monotonic() < deadline:
                message = self.c_ActiveMessage(pipeline, channel)
            assert max(message["freqs_hz"]) < 4000.0
        except Exception:
            raise
        finally:
            service.m_stop()

    def test_device_facts_keep_only_the_audio_device_keys(self) -> None:
        """The debug log gets the device facts of the stored settings and nothing else."""
        try:
            store = MagicMock()
            store.m_get_state_dict.return_value = {
                "global": {"sample_rate": 48000, "theme": "dark"}
            }
            facts = App_Read_Device_Facts(store)
            assert facts["sample_rate"] == 48000
            assert facts["buffer_size"] is None
            assert "theme" not in facts
        except Exception:
            raise
        finally:
            pass
