"""How fast one model ran on one device of this computer."""

import math

from src.dsp_core.denoise_status_keys import DenoiseStatusKeys


class ModelSpeedResult:
    """Outcome of one speed check; read only after construction."""

    __slots__ = ("m_model", "m_device", "m_p95_ms")

    def __init__(self, model: str, device: str, p95_ms: float) -> None:
        """model and device are the ids of the engine and the device key.

        p95_ms is the time per hop that 95% of the blocks stay below; infinite: it failed.
        """
        try:
            self.m_model: str = model
            self.m_device: str = device
            self.m_p95_ms: float = float(p95_ms)
        except Exception as exc:
            raise ValueError(f"Invalid ModelSpeedResult: {exc}") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize to JSON-safe values; a failed check has no time (None)."""
        try:
            return {
                DenoiseStatusKeys.MODEL: self.m_model,
                DenoiseStatusKeys.DEVICE: self.m_device,
                DenoiseStatusKeys.P95_MS: self.m_p95_ms if math.isfinite(self.m_p95_ms) else None,
            }
        except Exception:
            return {}
        finally:
            pass
