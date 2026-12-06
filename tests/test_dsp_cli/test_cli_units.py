"""Unit tests for OfflineBlockRenderer block size, channel isolation, and guards."""

import numpy as np

from src.dsp_cli import (
    AudioClip,
    CliConstants,
    ConfiguredNodeFactory,
    NodeSettings,
    OfflineBlockRenderer,
)
from src.dsp_nodes.aec import EchoCancellationNode
from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support import SampleAudio, SampleAudioConstants
from tests.support.cli_unit_constants import CliUnitConstants
from tests.support.named_factory import NamedFactory
from tests.support.nan_node import NanNode
from tests.support.unit_factory import UnitFactory


class TestOfflineBlockRenderer:
    """Renderer behaviour independent of the command line."""

    def test_length_preserved_for_non_block_multiple(self) -> None:
        """Verify non-block-multiple input clip length is preserved on output."""
        try:
            clip = AudioClip(
                SampleAudioConstants.RATE,
                [SampleAudio.s_Seconds(0.5)[: CliUnitConstants.ODD_FRAMES]],
            )
            res = OfflineBlockRenderer.s_Render(
                UnitFactory(PassthroughAudioNode), clip, None, CliUnitConstants.BLOCK
            )
            assert res.m_is_ok()
            res_data = res.m_get_data()
            assert res_data is not None
            out = res_data.m_clip
            assert (
                out.m_get_frames() == CliUnitConstants.ODD_FRAMES
                and out.m_get_channel_count() == 1
            )
            np.testing.assert_allclose(out.m_channels[0], clip.m_channels[0], atol=1e-7)
        except Exception:
            raise
        finally:
            pass

    def test_channels_are_independent_node_instances(self) -> None:
        """Verify stereo channels execute independent AudioNode instances."""
        try:
            left = SampleAudio.s_Seconds(CliUnitConstants.SECONDS)
            right = np.zeros_like(left)
            res = OfflineBlockRenderer.s_Render(
                UnitFactory(PassthroughAudioNode),
                AudioClip(SampleAudioConstants.RATE, [left, right]),
                None,
                CliUnitConstants.BLOCK,
            )
            result = res.m_get_data()
            assert result is not None
            assert len(result.m_telemetry) == 2
            assert float(np.max(np.abs(result.m_clip.m_channels[1]))) == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_reference_rate_mismatch_and_unsupported_rate_are_errors(self) -> None:
        """Verify mismatched reference rate or unsupported rate produces errors."""
        try:
            clip = AudioClip(SampleAudioConstants.RATE, [SampleAudio.s_Seconds(0.1)])
            bad_ref = AudioClip(CliUnitConstants.BAD_RATE_REF, [SampleAudio.s_Seconds(0.1)])
            assert OfflineBlockRenderer.s_Render(
                UnitFactory(PassthroughAudioNode), clip, bad_ref, CliUnitConstants.BLOCK
            ).m_is_err()
            low = AudioClip(CliUnitConstants.LOW_RATE, [SampleAudio.s_Seconds(0.1)])
            assert OfflineBlockRenderer.s_Render(
                UnitFactory(PassthroughAudioNode), low, None, CliUnitConstants.BLOCK
            ).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_non_finite_output_is_an_error(self) -> None:
        """Verify non-finite sample output fails OfflineBlockRenderer with MSG_NON_FINITE."""
        try:
            clip = AudioClip(SampleAudioConstants.RATE, [SampleAudio.s_Seconds(0.1)])
            res = OfflineBlockRenderer.s_Render(
                UnitFactory(NanNode), clip, None, CliUnitConstants.BLOCK
            )
            assert res.m_is_err() and res.m_get_message() == CliConstants.MSG_NON_FINITE
        except Exception:
            raise
        finally:
            pass

    def test_warnings_for_missing_unused_reference_and_bypass(self) -> None:
        """Verify renderer warnings for missing/unused reference and bypassed node."""
        try:
            clip = AudioClip(SampleAudioConstants.RATE, [SampleAudio.s_Seconds(0.1)])
            ref = AudioClip(SampleAudioConstants.RATE, [SampleAudio.s_Seconds(0.1)])
            missing = OfflineBlockRenderer.s_Render(
                UnitFactory(EchoCancellationNode), clip, None, CliUnitConstants.BLOCK
            ).m_get_data()
            assert missing is not None
            assert CliConstants.MSG_REF_MISSING_WARNING in missing.m_warnings
            unused = OfflineBlockRenderer.s_Render(
                UnitFactory(PassthroughAudioNode), clip, ref, CliUnitConstants.BLOCK
            ).m_get_data()
            assert unused is not None
            assert CliConstants.MSG_REF_UNUSED_WARNING in unused.m_warnings
            factory = ConfiguredNodeFactory(
                PassthroughAudioNode, SampleAudioConstants.RATE, NodeSettings(False, None, {})
            )
            bypassed = OfflineBlockRenderer.s_Render(
                NamedFactory(factory), clip, None, CliUnitConstants.BLOCK
            ).m_get_data()
            assert bypassed is not None
            assert CliConstants.MSG_BYPASSED_WARNING in bypassed.m_warnings
        except Exception:
            raise
        finally:
            pass
