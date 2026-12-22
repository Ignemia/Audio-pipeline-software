"""Inworld Voice Isolator streaming inside the child process (torch is imported lazily)."""

import importlib
import time
from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.i_hop_handler import IHopHandler
from src.dsp_inference.inference_constants import InferenceConstants as C


class InworldHopHandler(IHopHandler):
    """One 20 ms block in, one block out, a fixed number of samples later.

    The model returns samples when they are final, so they queue behind a fixed run of zeros
    that is long enough for every call to have a full block to give back.
    """

    def __init__(self) -> None:
        """Nothing is loaded until m_warm_up."""
        try:
            self.__m_torch: Any = None
            self.__m_model: Any = None
            self.__m_session: Any = None
            self.__m_queue: np.ndarray = np.zeros(0, np.float32)
            self.__m_delay: int = 0
            self.__m_p99_ms: float = 0.0
        except Exception as exc:
            raise RuntimeError("Failed to initialize InworldHopHandler") from exc
        finally:
            pass

    def m_get_delay_samples(self) -> int:
        """Return the fixed stream delay measured at warm-up."""
        try:
            return self.__m_delay
        except Exception:
            return 0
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

    def __m_open_session(self) -> Any:
        """Open a windowed stream that replays CUDA graphs."""
        try:
            return self.__m_model.stream(
                block_frames=C.INWORLD_BLOCK_HOPS,
                cuda_graphs=True,
                window_frames=C.INWORLD_WINDOW_FRAMES,
            )
        except Exception as exc:
            raise RuntimeError(f"Inworld stream failed: {exc}") from exc
        finally:
            pass

    def __m_push(self, hop: np.ndarray) -> np.ndarray:
        """Feed one block and return the samples that became final."""
        try:
            chunk = self.__m_torch.from_numpy(np.array(hop, dtype=np.float32))
            return self.__m_session.push(chunk).reshape(-1).float().cpu().numpy()
        except Exception as exc:
            raise RuntimeError(f"Inworld inference failed: {exc}") from exc
        finally:
            pass

    def m_warm_up(self) -> ServiceResult[bool]:
        """Load the model, record the graphs, measure delay and speed."""
        try:
            self.__m_torch = importlib.import_module("torch")
            isolation = importlib.import_module("inworld.voice_isolation")
            if not self.__m_torch.cuda.is_available():
                return ServiceResult.s_Err(C.MSG_INWORLD_NO_CUDA, StatusCode.ERROR, False)
            self.__m_torch.set_grad_enabled(False)
            self.__m_model = isolation.VoiceIsolator(
                C.INWORLD_REPO_ID,
                mode="streaming",
                lookahead_frames=C.INWORLD_LOOKAHEAD_FRAMES,
                device="cuda",
            )
            self.__m_session = self.__m_open_session()
            noise = np.random.default_rng(0)
            produced = 0
            shortfall = 0
            times: list[float] = []
            for index in range(C.INWORLD_WARMUP_BLOCKS):
                hop = (noise.standard_normal(C.INWORLD_BLOCK_SAMPLES) * 0.02).astype(np.float32)
                began = time.perf_counter()
                out = self.__m_push(hop)
                times.append((time.perf_counter() - began) * 1000.0)
                if not np.all(np.isfinite(out)):
                    return ServiceResult.s_Err(C.MSG_INWORLD_NOT_FINITE, StatusCode.ERROR, False)
                produced += out.size
                shortfall = max(shortfall, (index + 1) * C.INWORLD_BLOCK_SAMPLES - produced)
            self.__m_delay = shortfall
            self.__m_p99_ms = float(np.percentile(times[C.INWORLD_WARMUP_SKIP :], 99))
            if not self.m_reset():
                return ServiceResult.s_Err(C.MSG_INWORLD_START_FAILED, StatusCode.ERROR, False)
            if self.__m_p99_ms > C.INWORLD_SLOW_P99_MS:
                # A game may be running already: load anyway and only report it.
                return ServiceResult.s_Ok(True, f"{C.MSG_INWORLD_SLOW} ({self.__m_p99_ms:.1f} ms)")
            return ServiceResult.s_Ok(True, C.MSG_INWORLD_READY)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{C.MSG_INWORLD_START_FAILED}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_reset(self) -> bool:
        """Start a fresh stream and get its slow first blocks over with, on silence."""
        try:
            self.__m_session = self.__m_open_session()
            self.__m_queue = np.zeros(self.__m_delay, np.float32)
            silence = np.zeros(C.INWORLD_BLOCK_SAMPLES, np.float32)
            ignored = np.zeros(C.INWORLD_BLOCK_SAMPLES, np.float32)
            return all(self.m_handle(silence, ignored) for _ in range(C.INWORLD_RESET_BLOCKS))
        except Exception:
            return False
        finally:
            pass

    def m_handle(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Return the block that left the delay queue."""
        try:
            out = self.__m_push(hop_in)
            if not np.all(np.isfinite(out)):
                return False
            self.__m_queue = np.concatenate([self.__m_queue, out])
            if self.__m_queue.size < C.INWORLD_BLOCK_SAMPLES:
                return False
            hop_out[:] = self.__m_queue[: C.INWORLD_BLOCK_SAMPLES]
            self.__m_queue = self.__m_queue[C.INWORLD_BLOCK_SAMPLES :]
            return True
        except Exception:
            return False
        finally:
            pass
