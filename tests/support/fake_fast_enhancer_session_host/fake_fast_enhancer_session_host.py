"""FastEnhancer session stand-in: returns the spectrum unchanged and can inject NaN."""

from typing import Any

import numpy as np

from src.dsp_core import ServiceResult
from src.dsp_inference import OnnxSessionHost


class FakeFastEnhancerSessionHost(OnnxSessionHost):
    """Same tensors as the real S model: spec_in (1, 513, 1, 2) and three memories."""

    SHAPES: tuple[tuple[str, tuple[int, ...]], ...] = (
        ("spec_in", (1, 513, 1, 2)),
        ("cache_in_0", (1, 48, 48)),
        ("cache_in_1", (1, 48, 48)),
        ("cache_in_2", (1, 48, 48)),
    )

    def __init__(self) -> None:
        """Start healthy."""
        try:
            super().__init__()
            self.m_bad_calls: int = 0
            self.m_device_seen: object = None
        except Exception:
            raise
        finally:
            pass

    def m_load(
        self,
        model_path: str,
        device: object = None,
    ) -> ServiceResult[bool]:
        """Pretend the model loaded and remember where."""
        try:
            self.m_device_seen = device
            return ServiceResult.s_Ok(True, model_path)
        except Exception:
            raise
        finally:
            pass

    def m_get_input_names(self) -> tuple[str, ...]:
        """Return the tensor names."""
        try:
            return tuple(name for name, _ in self.SHAPES)
        except Exception:
            raise
        finally:
            pass

    def m_get_input_shape(self, name: str) -> tuple[int, ...]:
        """Return the shape of a tensor."""
        try:
            return dict(self.SHAPES).get(name, ())
        except Exception:
            raise
        finally:
            pass

    def m_run(self, feeds: dict[str, Any]) -> list[Any]:
        """Return the spectrum and counted memories; NaN for the next m_bad_calls calls."""
        try:
            spectrum = np.array(feeds["spec_in"], copy=True)
            if self.m_bad_calls > 0:
                self.m_bad_calls -= 1
                spectrum.fill(np.nan)
            return [spectrum, *(feeds[name] + 1.0 for name, _ in self.SHAPES[1:])]
        except Exception:
            raise
        finally:
            pass

    def m_unload(self) -> bool:
        """Nothing to drop."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass
