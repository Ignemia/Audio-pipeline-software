"""Drives an EqNode through its public interface and measures what comes out."""

from typing import Any

import numpy as np
from scipy.interpolate import PchipInterpolator

from src.dsp_core import NodeConfigMode
from src.dsp_nodes.eq import EqPresetCatalog, VoicePitch
from tests.support.milestone_plan_loader import MilestonePlanLoader


class EqProbe:
    """Specification values (DSP_SPECIFICATION 8.1) and audio measurements."""

    RATE: int = 48000
    BLOCK: int = 128
    IMPULSE: int = 2**19
    FLOOR: float = 1e-12
    BANDS_7: tuple[float, ...] = (60, 150, 400, 1000, 2400, 6000, 15000)
    BANDS_10: tuple[float, ...] = (31.25, 62.5, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)
    BANDS_15: tuple[float, ...] = (
        25, 40, 63, 100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000, 16000,
    )  # fmt: skip
    OLD_DEFAULT_GAINS: tuple[float, ...] = (-14, -8, -5, -6, -2, 1, 4, 6, 2.5, 0)

    @classmethod
    def c_Bands(cls, count: int) -> list[float]:
        """Band frequencies for a band count (EQ-R15)."""
        try:
            named = {7: cls.BANDS_7, 10: cls.BANDS_10, 15: cls.BANDS_15}
            if count in named:
                return [float(f) for f in named[count]]
            return [float(20.0 * 1000.0 ** (i / (count - 1))) for i in range(count)]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Params(freqs: list[float], gains: list[float], **extra: object) -> dict[str, object]:
        """A complete, consistent parameter batch."""
        try:
            batch: dict[str, object] = {
                "bandCount": len(freqs),
                "frequencies": [float(f) for f in freqs],
                "gains": [float(g) for g in gains],
                "slopes": [0.0] * len(freqs),
                "slopeManual": [0] * len(freqs),
            }
            batch.update(extra)
            return batch
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_PresetCurves() -> dict[str, tuple[float, ...]]:
        """Gains of every built-in curve: "flat" for a single one, "radio:low" with pitches."""
        try:
            curves: dict[str, tuple[float, ...]] = {}
            for preset in EqPresetCatalog.PRESETS:
                single = tuple(preset.m_curves) == (VoicePitch.GENERAL,)
                for pitch, gains in preset.m_curves.items():
                    curves[preset.m_id if single else f"{preset.m_id}:{pitch.value}"] = gains
            return curves
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_PresetParams(cls, reference: str) -> dict[str, object]:
        """The parameters the app writes for a preset; output gain is not part of them."""
        try:
            gains = list(cls.s_PresetCurves()[reference])
            return cls.s_Params(list(EqPresetCatalog.FREQUENCIES), gains, curveType="pchip")
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Node(cls) -> Any:
        """A fresh EqNode."""
        try:
            node_cls = MilestonePlanLoader.s_Require("M14", "src.dsp_nodes.eq", "EqNode")
            return node_cls(sample_rate=cls.RATE)
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Configured(
        cls,
        freqs: list[float],
        gains: list[float],
        mode: NodeConfigMode = NodeConfigMode.ADVANCED,
        **extra: object,
    ) -> Any:
        """An EqNode that accepted this curve."""
        try:
            node = cls.c_Node()
            res = node.m_apply_parameter_batch(cls.s_Params(freqs, gains, **extra), mode=mode)
            assert res.m_is_ok(), res.m_get_message()
            return node
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Run(cls, node: Any, signal: np.ndarray) -> np.ndarray:
        """Process signal block by block and return the whole output."""
        try:
            out = np.empty_like(signal)
            for start in range(0, len(signal), cls.BLOCK):
                block = signal[start : start + cls.BLOCK].copy()
                out[start : start + len(block)] = node.m_process(block)
            return out
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_Response(cls, node: Any) -> tuple[np.ndarray, np.ndarray]:
        """Measured magnitude in dB from the impulse response."""
        try:
            impulse = np.zeros(cls.IMPULSE, dtype=np.float32)
            impulse[0] = 1.0
            spectrum = np.abs(np.fft.rfft(cls.c_Run(node, impulse).astype(np.float64)))
            freqs = np.fft.rfftfreq(cls.IMPULSE, 1.0 / cls.RATE)
            return freqs, 20.0 * np.log10(np.maximum(spectrum, cls.FLOOR))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Drawn(bands: list[float], gains: list[float], query_hz: np.ndarray) -> np.ndarray:
        """Reference monotone curve over log2 Hz, flat beyond the end points (EQ 8.2)."""
        try:
            x = np.log2(np.asarray(bands, dtype=np.float64))
            query = np.clip(np.log2(query_hz), x[0], x[-1])
            return np.asarray(PchipInterpolator(x, gains)(query), dtype=np.float64)
        except Exception:
            raise
        finally:
            pass
