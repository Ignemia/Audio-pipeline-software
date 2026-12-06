"""Builds the shared near-end, reference, and microphone signals."""

import numpy as np

from tests.integration.integration_constants import IntegrationConstants
from tests.support import SampleAudio


class Scenario:
    """Builds the shared near-end, reference, and microphone signals."""

    @staticmethod
    def s_Near() -> np.ndarray:
        """Return clean vocal near-end clip."""
        try:
            return SampleAudio.s_Seconds(
                IntegrationConstants.SECONDS, IntegrationConstants.OFFSET_S
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Reference() -> np.ndarray:
        """Return far-end reference clip."""
        try:
            return SampleAudio.s_Seconds(
                IntegrationConstants.SECONDS, IntegrationConstants.REF_OFFSET_S
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Mic() -> np.ndarray:
        """Return mixed near-end plus echo microphone signal."""
        try:
            near = Scenario.s_Near()
            echo = SampleAudio.s_EchoOf(Scenario.s_Reference())
            n = min(near.shape[0], echo.shape[0])
            return (0.5 * near[:n] + IntegrationConstants.ECHO_MIX * echo[:n]).astype(np.float32)
        except Exception:
            raise
        finally:
            pass
