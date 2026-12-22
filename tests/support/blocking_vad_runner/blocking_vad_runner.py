"""Speech detector that hangs until the test lets it go on."""

import threading

import numpy as np


class BlockingVadRunner:
    """Counts the hops it finished."""

    def __init__(self) -> None:
        """Start closed."""
        try:
            self.m_open: threading.Event = threading.Event()
            self.m_entered: threading.Event = threading.Event()
            self.m_hops: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize BlockingVadRunner") from exc
        finally:
            pass

    def m_get_model_sample_rate(self) -> int:
        """Return 16 kHz."""
        try:
            return 16000
        except Exception:
            return 0
        finally:
            pass

    def m_get_hop_samples(self) -> int:
        """Return the size of the Silero hop."""
        try:
            return 512
        except Exception:
            return 0
        finally:
            pass

    def m_is_ready(self) -> bool:
        """Return True always."""
        try:
            return True
        except Exception:
            return False
        finally:
            pass

    def m_supports_singing(self) -> bool:
        """Return False always."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Nothing to clear."""
        try:
            return True
        except Exception:
            return False
        finally:
            pass

    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Wait for m_open, then report a half certain hop."""
        try:
            self.m_entered.set()
            self.m_open.wait(20.0)
            self.m_hops += 1
            out[0] = 0.5
            return hop.size > 0
        except Exception:
            return False
        finally:
            pass
