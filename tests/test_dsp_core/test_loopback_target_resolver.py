"""LoopbackTargetResolver decision table tests (refactor stage S3.2)."""

from src.audio import LoopbackTargetResolver, WasapiLoopbackConstants
from src.dsp_nodes.aec import AecParamKeys, EchoCancellationNode
from src.dsp_nodes.mic_input import MicInputNode
from tests.support.capability_test_constants import CapabilityTestConstants


class TestLoopbackTargetResolver:
    """One decision table for loopback."""

    def test_missing_or_non_consumer_node_is_idle_default(self) -> None:
        """Verify missing or non-ILoopbackConsumer nodes yield idle default target."""
        try:
            for node in (None, MicInputNode(sample_rate=CapabilityTestConstants.RATE)):
                target = LoopbackTargetResolver.s_Resolve(node, True)
                assert target.m_device == WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
                assert target.m_should_run is False
        except Exception:
            raise
        finally:
            pass

    def test_consumer_decision_table(self) -> None:
        """Verify LoopbackTargetResolver checks enabled, cancel_speaker_loop, and in_use."""
        try:
            aec = EchoCancellationNode(sample_rate=CapabilityTestConstants.RATE)
            aec.m_set_parameter(
                AecParamKeys.REF_DEVICE, CapabilityTestConstants.CUSTOM_DEVICE
            )
            on = LoopbackTargetResolver.s_Resolve(aec, True)
            assert (
                on.m_should_run is True
                and on.m_device == CapabilityTestConstants.CUSTOM_DEVICE
            )
            unused = LoopbackTargetResolver.s_Resolve(aec, False)
            assert (
                unused.m_should_run is False
                and unused.m_device == CapabilityTestConstants.CUSTOM_DEVICE
            )
            aec.m_set_parameter(AecParamKeys.CANCEL_SPEAKER_LOOP, False)
            assert LoopbackTargetResolver.s_Resolve(aec, True).m_should_run is False
            aec.m_set_parameter(AecParamKeys.CANCEL_SPEAKER_LOOP, True)
            aec.m_set_enabled(False)
            assert LoopbackTargetResolver.s_Resolve(aec, True).m_should_run is False
        except Exception:
            raise
        finally:
            pass
