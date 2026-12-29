"""DPDFNet session stand-in: returns the spectrum unchanged and can inject NaN."""

from typing import Any

import numpy as np

from tests.support.fake_session_host_base import FakeSessionHostBase


class FakeDpdfNetSessionHost(FakeSessionHostBase):
    """Same tensors as the real model: spec (1, 1, 481, 2) and one state vector."""

    STATE_SIZE: int = 8
    INIT_VALUE: float = 0.25

    def __init__(self) -> None:
        """Start healthy."""
        try:
            super().__init__()
            self.m_bad_calls: int = 0
            self.m_states_seen: list[np.ndarray] = []
        except Exception:
            raise
        finally:
            pass

    def m_script_input_names(self) -> tuple[str, ...]:
        """Return the two input names."""
        try:
            return ("spec", "state_in")
        except Exception:
            raise
        finally:
            pass

    def m_script_metadata(self) -> dict[str, str]:
        """Return the state description the real file carries."""
        try:
            return {
                "state_size": str(self.STATE_SIZE),
                "erb_norm_state_size": "2",
                "spec_norm_state_size": "2",
                "erb_norm_init": f"{self.INIT_VALUE},{self.INIT_VALUE}",
                "spec_norm_init": f"{self.INIT_VALUE},{self.INIT_VALUE}",
            }
        except Exception:
            raise
        finally:
            pass

    def m_script_run(self, feeds: dict[str, Any]) -> list[Any]:
        """Echo the spectrum; the next m_bad_calls results contain NaN."""
        try:
            state = np.array(feeds["state_in"], np.float32)
            self.m_states_seen.append(state)
            spectrum = np.array(feeds["spec"], np.float32)
            if self.m_bad_calls > 0:
                self.m_bad_calls -= 1
                spectrum[...] = np.nan
            return [spectrum, state + 1.0]
        except Exception:
            raise
        finally:
            pass
