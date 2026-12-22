"""Plain offline DPDFNet loop, written from the published streaming code (Apache-2.0)."""

import importlib
from typing import Any

import numpy as np


class DpdfNetReferenceLoop:
    """onnxruntime and numpy only; shares nothing with DpdfNetEngine."""

    WINDOW: int = 960
    HOP: int = 480

    @staticmethod
    def s_InitialState(session: Any) -> np.ndarray:
        """Build the first state from the metadata inside the model file."""
        try:
            meta = session.get_modelmeta().custom_metadata_map
            state = np.zeros(int(meta["state_size"]), np.float32)
            erb = np.array([float(x) for x in meta["erb_norm_init"].split(",")], np.float32)
            spec = np.array([float(x) for x in meta["spec_norm_init"].split(",")], np.float32)
            state[: erb.size] = erb
            state[erb.size : erb.size + spec.size] = spec
            return state
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Run(model_path: str, signal: np.ndarray) -> np.ndarray:
        """Return one output hop per input hop (the first frame is half silence)."""
        try:
            options = importlib.import_module("onnxruntime").SessionOptions()
            options.intra_op_num_threads = 1
            session = importlib.import_module("onnxruntime").InferenceSession(
                model_path, sess_options=options, providers=["CPUExecutionProvider"]
            )
            window_size = DpdfNetReferenceLoop.WINDOW
            hop = DpdfNetReferenceLoop.HOP
            ramp = np.sin(np.pi * (np.arange(window_size) + 0.5) / window_size)
            window = np.sin(0.5 * np.pi * ramp * ramp)
            spec_name, state_name = (node.name for node in session.get_inputs())
            state = DpdfNetReferenceLoop.s_InitialState(session)
            padded = np.concatenate((np.zeros(hop, np.float32), signal))
            overlap = np.zeros(window_size)
            hops = []
            for start in range(0, padded.size - window_size + 1, hop):
                spectrum = np.fft.rfft(padded[start : start + window_size] * window)
                tensor = np.stack((spectrum.real, spectrum.imag), axis=-1).astype(np.float32)
                result, state = session.run(
                    None, {spec_name: tensor[None, None], state_name: state}
                )
                frame = result[0, 0, :, 0] + 1j * result[0, 0, :, 1]
                overlap += np.fft.irfft(frame, n=window_size) * window
                hops.append(overlap[:hop].copy())
                overlap = np.concatenate((overlap[hop:], np.zeros(hop)))
            return np.concatenate(hops).astype(np.float32)
        except Exception:
            raise
        finally:
            pass
