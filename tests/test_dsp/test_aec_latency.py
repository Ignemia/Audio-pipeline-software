"""The delay Echo Cancellation reports equals the delay a click through it shows."""

import numpy as np
import pytest

from src.dsp_core import ILatencyReportingNode, NodeConfigMode
from src.dsp_nodes.aec import EchoCancellationNode


class TestEchoCancellationLatency:
    """Reported and measured delay agree for every block size and processing path."""

    RATE: int = 48000
    CLICK_AT: int = 8229  # off the hop grid, after the post-filter has settled
    CLICK_LEVEL: float = 0.5
    LENGTH: int = 16384
    FIFO: int = 128
    OVERLAP: int = 384

    @staticmethod
    def c_MakeNode(cancel: bool, depth_db: float, dereverb: bool) -> EchoCancellationNode:
        """Return an Advanced-mode node with the three switches that decide the delay."""
        try:
            node = EchoCancellationNode(sample_rate=TestEchoCancellationLatency.RATE)
            node.m_set_config_mode(NodeConfigMode.ADVANCED)
            assert node.m_set_parameter("cancelSpeakerLoop", cancel).m_is_ok()
            assert node.m_set_parameter("resDepthDb", depth_db).m_is_ok()
            assert node.m_set_parameter("dereverbEnabled", dereverb).m_is_ok()
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_MeasureClick(node: EchoCancellationNode, block: int) -> int:
        """Send one click through the node in blocks and return how many samples late it is."""
        try:
            click = np.zeros(TestEchoCancellationLatency.LENGTH, dtype=np.float32)
            click[TestEchoCancellationLatency.CLICK_AT] = TestEchoCancellationLatency.CLICK_LEVEL
            out = [
                node.m_process(click[start : start + block].copy()).copy()
                for start in range(0, click.shape[0] - block + 1, block)
            ]
            peak = int(np.argmax(np.abs(np.concatenate(out))))
            return peak - TestEchoCancellationLatency.CLICK_AT
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("block", [64, 128, 256, 480, 512, 1024, 2048, 4096, 8192])
    @pytest.mark.parametrize(
        ("cancel", "depth_db", "dereverb", "has_overlap", "is_active"),
        [
            (True, 18.0, True, True, True),
            (True, 18.0, False, True, True),
            (True, 0.0, True, True, True),
            (True, 0.0, False, False, True),
            (False, 18.0, True, True, True),
            (False, 18.0, False, False, False),
        ],
    )
    def test_reported_delay_matches_a_click(
        self,
        block: int,
        cancel: bool,
        depth_db: float,
        dereverb: bool,
        has_overlap: bool,
        is_active: bool,
    ) -> None:
        """The hop FIFO is skipped only for 128-sample blocks; the overlap only with the STFT."""
        try:
            node = self.c_MakeNode(cancel, depth_db, dereverb)
            assert isinstance(node, ILatencyReportingNode)
            measured = self.c_MeasureClick(node, block)
            fifo = self.FIFO if is_active and block != self.FIFO else 0
            assert measured == fifo + (self.OVERLAP if has_overlap else 0)
            assert node.m_get_latency_samples() == measured
        except Exception:
            raise
        finally:
            pass

    def test_delay_follows_a_change_of_block_size(self) -> None:
        """After the engine changes its block size, the report follows with the next block."""
        try:
            node = self.c_MakeNode(True, 18.0, True)
            for block in (128, 512, 128):
                measured = self.c_MeasureClick(node, block)
                assert node.m_get_latency_samples() == measured
                node.m_reset()
        except Exception:
            raise
        finally:
            pass

    def test_default_node_reports_delay_before_the_first_block(self) -> None:
        """Before any sound, the delay of the usual framed path is reported."""
        try:
            node = EchoCancellationNode(sample_rate=self.RATE)
            assert node.m_get_latency_samples() == self.FIFO + self.OVERLAP
        except Exception:
            raise
        finally:
            pass

    def test_reset_restores_framed_latency_after_128_sample_block(self) -> None:
        """m_reset restores the default framed latency after an unframed 128-sample block."""
        try:
            node = self.c_MakeNode(True, 18.0, True)
            assert self.c_MeasureClick(node, self.FIFO) == self.OVERLAP
            assert node.m_get_latency_samples() == self.OVERLAP
            assert node.m_reset() is True
            assert node.m_get_latency_samples() == self.FIFO + self.OVERLAP
        except Exception:
            raise
        finally:
            pass

    def test_dereverb_at_zero_strength_adds_no_delay(self) -> None:
        """It does nothing, so a click is no later than with dereverb switched off."""
        try:
            node = self.c_MakeNode(True, 0.0, True)
            assert node.m_set_parameter("dereverbStrength", 0).m_is_ok()
            assert self.c_MeasureClick(node, self.FIFO) == 0
            assert node.m_get_latency_samples() == 0
        except Exception:
            raise
        finally:
            pass
