"""The crossfade of the monitor on the audio thread."""

import numpy as np
import pytest

from src.dsp_graph import AudioGraphService, AuditionSelection
from src.dsp_graph.audition_constants import AuditionConstants
from src.dsp_graph.audition_renderer import AuditionRenderer
from tests.support.allocation_meter import AllocationMeter


class TestAuditionFadeMemory:
    """Both faded sounds are float32, so the blend needs no conversion buffer."""

    def test_a_faded_block_takes_no_buffer(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """NumPy would hold 32 KB here to widen 4096 samples to float64."""
        try:
            samples = 4096
            monkeypatch.setattr(AuditionConstants, "CROSSFADE_MS", 1000.0)  # fades it all
            graph = AudioGraphService()
            renderer = AuditionRenderer(graph, 48000, samples)
            plan = graph.m_get_active_plan()
            raw = np.zeros(samples, dtype=np.float32)
            solo = AuditionSelection.s_FromNodeIds(("mic_input",))
            master = AuditionSelection()
            assert solo != master
            turns = [solo, master]

            def fade_one_block() -> bool:
                """Switch, so that the block is faded, and render it."""
                try:
                    turns.reverse()
                    assert renderer.m_set_selection(turns[0]).m_is_ok()
                    renderer.m_render(raw, raw, plan, raw, False)
                    return True
                except Exception:
                    raise
                finally:
                    pass

            assert fade_one_block()
            assert AllocationMeter.s_PeakBytes(fade_one_block, repeats=4) < samples * 4
        except Exception:
            raise
        finally:
            pass
