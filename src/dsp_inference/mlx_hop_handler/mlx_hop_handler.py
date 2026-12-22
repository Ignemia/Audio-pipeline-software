"""Inworld Voice Isolator on the graphics part of an Apple chip (MLX, imported lazily)."""

import importlib.util
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.i_hop_handler import IHopHandler
from src.dsp_inference.inference_constants import InferenceConstants as C
from src.dsp_inference.mlx_runtime_locator import MlxRuntimeLocator


class MlxHopHandler(IHopHandler):
    """One 20 ms block in, one block out, a fixed number of samples later. Not tried on a Mac yet.

    Every method must run on one and the same thread: MLX ties its work to the thread.
    """

    def __init__(
        self,
        locator: MlxRuntimeLocator | None = None,
        load_code: Callable[[Path], Any] | None = None,
    ) -> None:
        """load_code replaces the downloaded program file in tests."""
        try:
            self.__m_locator: MlxRuntimeLocator = locator or MlxRuntimeLocator()
            self.__m_load_code: Callable[[Path], Any] = load_code or MlxHopHandler.s_LoadCode
            self.__m_model: Any = None
            self.__m_stream: Any = None
            self.__m_queue: np.ndarray = np.zeros(0, np.float32)
            self.__m_delay: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize MlxHopHandler") from exc
        finally:
            pass

    @staticmethod
    def s_LoadCode(path: Path) -> Any:
        """Import the program file that belongs to the weights; its hash was checked before."""
        try:
            spec = importlib.util.spec_from_file_location(C.MLX_MODULE_NAME, path)
            if spec is None or spec.loader is None:
                raise ImportError(str(path))
            module = importlib.util.module_from_spec(spec)
            sys.modules[C.MLX_MODULE_NAME] = module
            spec.loader.exec_module(module)
            return module
        except Exception as exc:
            raise RuntimeError(f"{C.MSG_INWORLD_START_FAILED}: {exc}") from exc
        finally:
            pass

    def m_get_delay_samples(self) -> int:
        """Return the fixed delay measured at warm-up."""
        try:
            return self.__m_delay
        except Exception:
            return 0
        finally:
            pass

    def m_warm_up(self) -> ServiceResult[bool]:
        """Load the model, run more than one of its 6 s windows and measure the delay."""
        try:
            checked = self.__m_locator.m_check_files()
            if checked.m_is_err():
                return checked
            folder = self.__m_locator.m_get_dir()
            code = self.__m_load_code(folder / C.MLX_CODE_FILE)
            self.__m_model = code.VoiceIsolator(folder, C.INWORLD_LOOKAHEAD_FRAMES)
            self.m_reset()
            noise = np.random.default_rng(0)
            produced = 0
            shortfall = 0
            for index in range(C.MLX_WARMUP_BLOCKS):
                block = (noise.standard_normal(C.INWORLD_BLOCK_SAMPLES) * 0.02).astype(np.float32)
                out = np.asarray(self.__m_stream.push(block))
                if not np.isfinite(out).all():
                    return ServiceResult.s_Err(C.MSG_INWORLD_NOT_FINITE, StatusCode.ERROR, False)
                produced += out.size
                shortfall = max(shortfall, (index + 1) * C.INWORLD_BLOCK_SAMPLES - produced)
            self.__m_delay = shortfall
            if not self.m_reset():
                return ServiceResult.s_Err(C.MSG_INWORLD_START_FAILED, StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, C.MSG_INWORLD_READY)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{C.MSG_INWORLD_START_FAILED}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_reset(self) -> bool:
        """Start a fresh stream."""
        try:
            self.__m_stream = self.__m_model.stream(block_frames=C.INWORLD_BLOCK_HOPS)
            self.__m_queue = np.zeros(self.__m_delay, np.float32)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_handle(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Return the block that left the delay queue."""
        try:
            out = np.asarray(self.__m_stream.push(hop_in), np.float32)
            if not np.isfinite(out).all():
                return False
            self.__m_queue = np.concatenate((self.__m_queue, out))
            if self.__m_queue.size < C.INWORLD_BLOCK_SAMPLES:
                return False
            hop_out[:] = self.__m_queue[: C.INWORLD_BLOCK_SAMPLES]
            self.__m_queue = self.__m_queue[C.INWORLD_BLOCK_SAMPLES :]
            return True
        except Exception:
            return False
        finally:
            pass
