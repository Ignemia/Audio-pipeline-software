"""DPDFNet-8 on the project's own noisy recordings (skipped without the model)."""

import numpy as np
import pytest
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

from src.dsp_inference import (
    InferenceConstants,
    InferenceDevice,
    ModelAssetCatalog,
    ModelAssetLocator,
    OnnxSessionHost,
)
from tests.support import SampleAudioConstants
from tests.support.denoise_harness import DenoiseHarness as H

SECONDS = 10


class TestDenoiseQuality:
    """Runs on the processor, so the result does not depend on the graphics card."""

    @staticmethod
    def c_Load(name: str) -> np.ndarray:
        """Read a sample and remove rumble below 100 Hz, as the high-pass node would."""
        try:
            rate, data = wavfile.read(SampleAudioConstants.PATH.parent / name)
            assert rate == H.RATE
            filtered = sosfilt(
                butter(4, 100.0, "highpass", fs=H.RATE, output="sos"),
                data[: SECONDS * H.RATE].astype(np.float64) / 32768.0,
            )
            return np.asarray(filtered, np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_SiSdr(estimate: np.ndarray, target: np.ndarray) -> float:
        """Return the scale-invariant signal-to-distortion ratio in dB."""
        try:
            wanted = target.astype(np.float64) - np.mean(target)
            found = estimate.astype(np.float64) - np.mean(estimate)
            part = np.dot(found, wanted) / np.dot(wanted, wanted) * wanted
            return 10.0 * float(np.log10(np.sum(part**2) / np.sum((found - part) ** 2)))
        except Exception:
            raise
        finally:
            pass

    def test_improves_project_samples(self) -> None:
        """Each of the three pairs gets better, by at least 4 dB on average."""
        try:
            engine_class = H.s_Class("DpdfNetEngine")
            spec = ModelAssetCatalog.s_Get(InferenceConstants.ID_DPDFNET8).m_get_data()
            assert spec is not None
            path = ModelAssetLocator().m_resolve(spec)
            if path.m_is_err() or not OnnxSessionHost.s_IsRuntimeAvailable():
                pytest.skip("DPDFNet-8 or onnxruntime is not installed")
            engine = engine_class(str(path.m_get_data()), InferenceDevice.CPU)
            assert engine.m_start().m_is_ok()
            gains = []
            for speaker in (1, 2, 3):
                clean = self.c_Load(f"speaker_{speaker}_clean_48k.wav")
                noisy = self.c_Load(f"speaker_{speaker}_noisy_48k.wav")
                assert engine.m_reset()
                out = np.zeros_like(noisy)
                for start in range(0, noisy.size, H.HOP):
                    assert engine.m_process_hop(
                        noisy[start : start + H.HOP], out[start : start + H.HOP]
                    )
                delay = engine.m_get_core_latency_samples()
                gain = self.c_SiSdr(out[delay:], clean[:-delay]) - self.c_SiSdr(noisy, clean)
                print(f"speaker {speaker}: {gain:+.1f} dB")
                gains.append(gain)
            assert min(gains) > 0.0 and float(np.mean(gains)) >= 4.0
        except Exception:
            raise
        finally:
            pass
