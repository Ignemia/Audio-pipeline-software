"""OnnxSessionHost stand-in returning scripted ResonantVAD-CNN outputs (no onnxruntime needed)."""

from typing import Any

import numpy as np

from tests.support.fake_session_host_base import FakeSessionHostBase


class FakeOnnxSessionHost(FakeSessionHostBase):
    """Streaming-contract host: constant probabilities, a state that counts the calls."""

    def __init__(
        self,
        speech: float = 0.9,
        singing: float = 0.1,
        state_size: int = 8,
        input_names: tuple[str, ...] = ("features", "state_in"),
        output_names: tuple[str, ...] = ("probs", "state_out"),
    ) -> None:
        """Script the two heads, the state width and the advertised input names."""
        try:
            super().__init__()
            self.m_speech: float = speech
            self.m_singing: float = singing
            self.m_state_size: int = state_size
            self.m_input_names: tuple[str, ...] = input_names
            self.m_output_names: tuple[str, ...] = output_names
            self.m_feeds_seen: list[dict[str, np.ndarray]] = []
        except Exception:
            raise
        finally:
            pass

    def m_script_input_names(self) -> tuple[str, ...]:
        """Return the scripted input names."""
        try:
            return self.m_input_names
        except Exception:
            raise
        finally:
            pass

    def m_script_input_shape(self, name: str) -> tuple[int, ...]:
        """Return (1, state_size) for the state input and (1, 64) for the features."""
        try:
            return (1, self.m_state_size) if name == "state_in" else (1, 64)
        except Exception:
            raise
        finally:
            pass

    def m_script_output_names(self) -> tuple[str, ...]:
        """Return the contract output names."""
        try:
            return self.m_output_names
        except Exception:
            raise
        finally:
            pass

    def m_script_run(self, feeds: dict[str, Any]) -> list[Any]:
        """Record a copy of the feeds and return the scripted heads plus an incremented state."""
        try:
            self.m_feeds_seen.append({k: np.array(v, copy=True) for k, v in feeds.items()})
            probs = np.array([[self.m_speech, self.m_singing]], dtype=np.float32)
            state = np.asarray(feeds["state_in"], dtype=np.float32) + 1.0
            by_name = {"probs": probs, "state_out": state}
            return [by_name[name] for name in self.m_output_names]
        except Exception:
            raise
        finally:
            pass
