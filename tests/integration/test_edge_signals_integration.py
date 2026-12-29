"""The whole default chain on the signals that break filters, at every usual sample rate."""

import numpy as np
import pytest

from src.config import RuntimeEnvironmentMode
from src.dsp_core import NodeIds
from src.dsp_output_controls import LevelStageConstants
from tests.integration.integration_constants import IntegrationConstants
from tests.integration.utils import Integration_Run_Pipeline

pytestmark = pytest.mark.integration


class TestEdgeSignals:
    """Silence, a constant offset and full-scale clicks; Fail_On_Node_Faults watches the nodes."""

    SECONDS: float = 1.0
    DC_LEVEL: float = 0.5
    # The filters forget a step within this time; after it only the noise floor may be left.
    SETTLE_SECONDS: float = 0.5
    FLOOR: float = 1e-6
    HEARD: float = 0.1
    # These shut on anything but a voice, so without them the signal reaches the nodes behind.
    VOICE_FILTERS: tuple[str, ...] = (NodeIds.GATE, NodeIds.SPEECH_GATE, NodeIds.DENOISE)

    @staticmethod
    def c_Signal(name: str, sample_count: int) -> np.ndarray:
        """Return silence, a constant offset, or full-scale clicks of both signs."""
        try:
            signal = np.zeros(sample_count, dtype=np.float32)
            if name == "offset":
                signal[:] = TestEdgeSignals.DC_LEVEL
            elif name == "clicks":
                quarter = sample_count // 4
                signal[quarter], signal[2 * quarter], signal[-1] = 1.0, -1.0, 1.0
            return signal
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("sample_rate", [44100, 48000, 96000])
    @pytest.mark.parametrize("is_shut", [True, False])
    @pytest.mark.parametrize("name", ["silence", "offset", "clicks"])
    def test_the_chain_stays_finite_and_below_full_scale(
        self, name: str, is_shut: bool, sample_rate: int
    ) -> None:
        """Every sample is finite and at most full scale; silence and an offset end silent."""
        try:
            blocks = round(self.SECONDS * sample_rate) // IntegrationConstants.BLOCK
            signal = self.c_Signal(name, blocks * IntegrationConstants.BLOCK)
            master, _ = Integration_Run_Pipeline(
                RuntimeEnvironmentMode.FULL_WORKSTATION,
                signal,
                np.zeros_like(signal),
                sample_rate=sample_rate,
                loads_models=is_shut,
                bypassed=() if is_shut else self.VOICE_FILTERS,
            )
            assert np.isfinite(master).all()
            assert float(np.max(np.abs(master))) <= LevelStageConstants.SAFETY_LIMIT
            settled = master[round(self.SETTLE_SECONDS * sample_rate) :]
            if name == "silence":
                assert not master.any(), "nothing may be lifted out of digital silence"
            elif not is_shut:
                assert float(np.max(np.abs(master))) > self.HEARD, "the signal gets through"
            if name == "offset":
                assert float(np.max(np.abs(settled))) < self.FLOOR
        except Exception:
            raise
        finally:
            pass
