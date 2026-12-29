"""The delay that a node learns together with the state of the gate before it."""

import numpy as np
import pytest

from src.dsp_core import AudioNode
from src.dsp_graph.chain_executor import ChainExecutor
from src.dsp_nodes.limiter import PeakLimiterNode
from src.dsp_nodes.speech_gate import SpeechGateNode
from tests.support.dummy_gain_node import DummyGainNode


class TestChainGateDelay:
    """The same rule as for the delay of the voice: a node that is off delays nothing."""

    def test_a_switched_off_node_adds_no_delay(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Else AI Denoise starts to rest later than it needs to."""
        try:
            told: dict[str, int] = {}

            def record(node: AudioNode, gate: AudioNode | None, delay: int) -> bool:
                """Keep the delay that the node is told."""
                try:
                    told[node.m_get_node_id()] = delay
                    return gate is not None
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(ChainExecutor, "c_TellGateState", record)
            limiter = PeakLimiterNode()
            assert limiter.m_get_latency_samples() > 0
            assert limiter.m_set_enabled(False)
            chain = (SpeechGateNode(), limiter, DummyGainNode("after"))
            ChainExecutor.s_Run(np.zeros(128, dtype=np.float32), chain)
            assert told["after"] == 0
        except Exception:
            raise
        finally:
            pass
