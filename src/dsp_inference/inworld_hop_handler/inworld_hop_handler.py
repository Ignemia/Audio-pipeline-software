"""Inworld Voice Isolator streaming inside the child process (torch is imported lazily)."""

import importlib
from typing import Any

import numpy as np

from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_inference.delayed_hop_handler import DelayedHopHandler
from src.dsp_inference.inference_constants import InferenceConstants


class InworldHopHandler(DelayedHopHandler):
    """The PyTorch model on an NVIDIA card, one 20 ms block at a time."""

    RESET_BLOCKS: int = InferenceConstants.INWORLD_RESET_BLOCKS

    def __init__(self) -> None:
        """Nothing is loaded until m_warm_up."""
        try:
            super().__init__()
            self.__m_torch: Any = None
            self.__m_model: Any = None
            self.__m_session: Any = None
            self.__m_p99_ms: float = 0.0
        except Exception as exc:
            raise RuntimeError("Failed to initialize InworldHopHandler") from exc
        finally:
            pass

    def m_get_warmup_p99_ms(self) -> float:
        """Return the slowest one percent of the warm-up blocks."""
        try:
            return self.__m_p99_ms
        except Exception:
            return 0.0
        finally:
            pass

    def m_open_stream(self) -> bool:
        """Open a windowed stream that replays CUDA graphs."""
        try:
            self.__m_session = self.__m_model.stream(
                block_frames=InferenceConstants.INWORLD_BLOCK_HOPS,
                cuda_graphs=True,
                window_frames=InferenceConstants.INWORLD_WINDOW_FRAMES,
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"{InferenceConstants.MSG_INWORLD_STREAM_FAILED}: {exc}") from exc
        finally:
            pass

    def m_push(self, block: np.ndarray) -> np.ndarray:
        """Feed one block and return the samples that became final."""
        try:
            chunk = self.__m_torch.from_numpy(np.array(block, dtype=np.float32))
            return self.__m_session.push(chunk).reshape(-1).float().cpu().numpy()
        except Exception as exc:
            raise RuntimeError(f"{InferenceConstants.MSG_INWORLD_INFERENCE_FAILED}: {exc}") from exc
        finally:
            pass

    def m_warm_up(self) -> ServiceResult[bool]:
        """Load the model, record the graphs, measure delay and speed."""
        try:
            self.__m_torch = importlib.import_module("torch")
            isolation = importlib.import_module("inworld.voice_isolation")
            if not self.__m_torch.cuda.is_available():
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_INWORLD_NO_CUDA, StatusCode.ERROR, False
                )
            self.__m_torch.set_grad_enabled(False)
            self.__m_model = isolation.VoiceIsolator(
                InferenceConstants.INWORLD_REPO_ID,
                mode="streaming",
                lookahead_frames=InferenceConstants.INWORLD_LOOKAHEAD_FRAMES,
                device="cuda",
            )
            measured = self.m_measure(InferenceConstants.INWORLD_WARMUP_BLOCKS)
            times = measured.m_get_data()
            if measured.m_is_err() or times is None:
                return ServiceResult.s_Err(measured.m_get_message(), StatusCode.ERROR, False)
            self.__m_p99_ms = float(
                np.percentile(
                    times[InferenceConstants.INWORLD_WARMUP_SKIP :],
                    DspBaseConstants.LATE_PERCENTILE,
                )
            )
            if self.__m_p99_ms > InferenceConstants.INWORLD_SLOW_P99_MS:
                # A game may be running already: load anyway and only report it.
                return ServiceResult.s_Ok(
                    True, f"{InferenceConstants.MSG_INWORLD_SLOW} ({self.__m_p99_ms:.1f} ms)"
                )
            return ServiceResult.s_Ok(True, InferenceConstants.MSG_INWORLD_READY)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_INWORLD_START_FAILED}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass
