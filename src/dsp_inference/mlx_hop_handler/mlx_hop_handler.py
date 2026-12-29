"""Inworld Voice Isolator on the graphics part of an Apple chip (MLX, imported lazily)."""

import importlib.util
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.delayed_hop_handler import DelayedHopHandler
from src.dsp_inference.inference_constants import InferenceConstants
from src.dsp_inference.mlx_runtime_locator import MlxRuntimeLocator


class MlxHopHandler(DelayedHopHandler):
    """The MLX model on an Apple chip, one 20 ms block at a time. Not tried on a Mac yet.

    Every method must run on one and the same thread: MLX ties its work to the thread.
    """

    def __init__(
        self,
        locator: MlxRuntimeLocator | None = None,
        load_code: Callable[[Path], Any] | None = None,
    ) -> None:
        """load_code replaces the downloaded program file in tests."""
        try:
            super().__init__()
            self.__m_locator: MlxRuntimeLocator = locator or MlxRuntimeLocator()
            self.__m_load_code: Callable[[Path], Any] = load_code or MlxHopHandler.c_LoadCode
            self.__m_model: Any = None
            self.__m_stream: Any = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize MlxHopHandler") from exc
        finally:
            pass

    @staticmethod
    def c_LoadCode(path: Path) -> Any:
        """Import the program file that belongs to the weights; its hash was checked before."""
        try:
            spec = importlib.util.spec_from_file_location(InferenceConstants.MLX_MODULE_NAME, path)
            if spec is None or spec.loader is None:
                raise ImportError(str(path))
            module = importlib.util.module_from_spec(spec)
            sys.modules[InferenceConstants.MLX_MODULE_NAME] = module
            spec.loader.exec_module(module)
            return module
        except Exception as exc:
            raise RuntimeError(f"{InferenceConstants.MSG_INWORLD_START_FAILED}: {exc}") from exc
        finally:
            pass

    def m_open_stream(self) -> bool:
        """Open a fresh stream."""
        try:
            self.__m_stream = self.__m_model.stream(
                block_frames=InferenceConstants.INWORLD_BLOCK_HOPS
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"{InferenceConstants.MSG_INWORLD_STREAM_FAILED}: {exc}") from exc
        finally:
            pass

    def m_push(self, block: np.ndarray) -> np.ndarray:
        """Feed one block and return the samples that became final."""
        try:
            return np.asarray(self.__m_stream.push(block), np.float32)
        except Exception as exc:
            raise RuntimeError(f"{InferenceConstants.MSG_INWORLD_INFERENCE_FAILED}: {exc}") from exc
        finally:
            pass

    def m_warm_up(self) -> ServiceResult[bool]:
        """Load the model, run more than one of its 6 s windows and measure the delay."""
        try:
            checked = self.__m_locator.m_check_files()
            if checked.m_is_err():
                return checked
            folder = self.__m_locator.m_get_dir()
            code = self.__m_load_code(folder / InferenceConstants.MLX_CODE_FILE)
            self.__m_model = code.VoiceIsolator(folder, InferenceConstants.INWORLD_LOOKAHEAD_FRAMES)
            measured = self.m_measure(InferenceConstants.MLX_WARMUP_BLOCKS)
            if measured.m_is_err():
                return ServiceResult.s_Err(measured.m_get_message(), StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, InferenceConstants.MSG_INWORLD_READY)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_INWORLD_START_FAILED}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass
