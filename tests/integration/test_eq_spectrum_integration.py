"""M14 and M15 integration: a shaped equalizer and the live spectrum in the default chain.

Also the smoke test of M15. No audio device is opened: recorded voices run through the pipeline.
"""

import numpy as np
import pytest

from src.app import DefaultPipelineCatalog
from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_core import AudioNode, IResponseCurveNode, NodeConfigMode, NodeIds
from src.dsp_graph import AudioPipelineService
from tests.support.eq_probe import EqProbe
from tests.support.sample_audio import SampleAudio
from tests.support.sample_audio_constants import SampleAudioConstants
from tests.support.spectrum_reference import SpectrumReference as Ref
from tests.support.spectrum_rig import SpectrumRig

pytestmark = [pytest.mark.integration, pytest.mark.smoke]


class TestEqSpectrumIntegration:
    """The implemented-only chain with its default settings, except for the curve."""

    RATE: int = SampleAudioConstants.RATE
    BLOCK: int = 480
    SHAPED_DB: tuple[float, ...] = (-18, -18, -18, 0, 0, 0, 3, 6, 6, 3)
    CLIP_S: float = 8.0
    SETTLE_FRAMES: int = 15
    LOW_HZ: float = 100.0  # the three removed bands reach a little above this
    CURVE_FROM_HZ: float = 400.0  # clear of the steep edge of the removed bands

    @classmethod
    def c_Rig(cls) -> tuple[SpectrumRig, AudioNode]:
        """The default chain with the shaped curve, and its equalizer."""
        try:
            graph = DefaultPipelineCatalog.s_BuildGraph(
                RuntimeEnvironmentPolicy(mode=RuntimeEnvironmentMode.IMPLEMENTED_ONLY)
            )
            nodes = {node.m_get_node_id(): node for node in graph.m_get_all_nodes()}
            equalizer = nodes[NodeIds.EQ]
            batch = EqProbe.s_Params(list(EqProbe.BANDS_10), list(cls.SHAPED_DB))
            applied = equalizer.m_apply_parameter_batch(
                batch, enabled=True, mode=NodeConfigMode.ADVANCED
            )
            assert applied.m_is_ok(), applied.m_get_message()
            pipeline = AudioPipelineService(graph, cls.RATE, cls.BLOCK)
            rig = SpectrumRig(equalizer, cls.RATE, cls.BLOCK, pipeline=pipeline)
            return rig, equalizer
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("name", ["speaker_1_clean", "speaker_2_noisy"])
    def test_spectrum_shows_the_shaped_curve_until_the_bypass(self, name: str) -> None:
        """After minus before follows the reported curve; bypassed, both sides are the same."""
        try:
            rig, equalizer = self.c_Rig()
            assert rig.m_service.m_start()
            voice = SampleAudio.s_Named(name, self.CLIP_S)
            frames = rig.m_play(voice)[self.SETTLE_FRAMES :]
            assert all(frame.m_active for frame in frames)
            freqs = frames[0].m_freqs_hz
            shift = Ref.s_MedianShift(
                np.array([frame.m_before_db for frame in frames]),
                np.array([frame.m_after_db for frame in frames]),
            )
            assert isinstance(equalizer, IResponseCurveNode)
            report = equalizer.m_get_response_curve().m_get_data()
            assert report is not None
            drawn_hz = np.asarray(report.m_freqs_hz, dtype=np.float64)
            drawn_db = np.asarray(report.m_response_db, dtype=np.float64)
            drawn = np.interp(np.log(freqs), np.log(drawn_hz), drawn_db)
            heard = ~np.isnan(shift)
            low, shaped = heard & (freqs < self.LOW_HZ), heard & (freqs > self.CURVE_FROM_HZ)
            assert np.sum(low) >= 1 and np.max(shift[low]) <= -35.0
            assert np.sum(shaped) >= 30
            assert np.max(np.abs(shift[shaped] - drawn[shaped])) <= 1.0
            assert np.max(drawn[shaped]) >= 5.0

            assert equalizer.m_set_enabled(False)
            last = rig.m_play(voice[: 2 * self.RATE])[-1]
            assert last.m_active and np.max(last.m_before_db) > Ref.AUDIBLE_DB
            assert np.max(np.abs(last.m_after_db - last.m_before_db)) <= 0.01
        except Exception:
            raise
        finally:
            pass

    def test_watching_does_not_change_the_sound(self) -> None:
        """The master output is finite, audible and the same with and without a viewer."""
        try:
            voice = SampleAudio.s_Named("speaker_1_clean", 3.0)
            outputs = []
            for watched in (False, True):
                rig, _ = self.c_Rig()
                if watched:
                    assert rig.m_service.m_start()
                blocks = [
                    rig.m_pipeline.m_process_block(voice[start : start + self.BLOCK].copy())
                    .m_get_master_buffer()
                    .copy()
                    for start in range(0, voice.shape[0], self.BLOCK)
                ]
                outputs.append(np.concatenate(blocks))
            assert np.all(np.isfinite(outputs[0])) and np.max(np.abs(outputs[0])) > 0.01
            assert np.array_equal(outputs[0], outputs[1])
        except Exception:
            raise
        finally:
            pass
