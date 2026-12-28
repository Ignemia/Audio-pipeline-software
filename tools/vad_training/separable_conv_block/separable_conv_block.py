"""Causal depthwise-separable residual block (depthwise k, pointwise 1x1, BN, ReLU, dropout)."""

from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from tools.app_log import AppLog
from tools.vad_training.torch_module_host import TorchModuleHost


class SeparableConvBlock:
    """One block; the same weights run on whole sequences (training) and frame by frame (stream).

    m_forward left-pads with zeros, m_forward_step takes the previous (k-1)*d input frames as a
    cache. Both give identical outputs in eval mode, which the ONNX parity gate relies on.
    """

    def __init__(self, host: TorchModuleHost, channels: int, kernel: int, dilation: int) -> None:
        """Store the geometry; the torch layers are created by m_build."""
        try:
            self.__m_host: TorchModuleHost = host
            self.m_channels: int = channels
            self.m_kernel: int = kernel
            self.m_dilation: int = dilation
            self.__m_layers: Any = None
            self.__m_dropout: float = 0.0
        except Exception as exc:
            raise RuntimeError("Failed to initialize SeparableConvBlock") from exc
        finally:
            pass

    def m_cache_length(self) -> int:
        """Number of past input frames the block needs: (k - 1) * dilation."""
        try:
            return (self.m_kernel - 1) * self.m_dilation
        except Exception as exc:
            return AppLog.s_Handled(exc, 0)
        finally:
            pass

    def m_build(self, dropout: float) -> ServiceResult[Any]:
        """Create the layer container (a torch ModuleDict) and return it for registration."""
        try:
            res = self.__m_host.m_get_module("torch")
            torch = res.m_get_data()
            if res.m_is_err() or torch is None:
                return ServiceResult.s_Err(res.m_get_message(), StatusCode.ERROR)
            nn = torch.nn
            c = self.m_channels
            self.__m_dropout = dropout
            self.__m_layers = nn.ModuleDict(
                {
                    "dw": nn.Conv1d(c, c, self.m_kernel, dilation=self.m_dilation, groups=c),
                    "pw": nn.Conv1d(c, c, 1),
                    "bn": nn.BatchNorm1d(c),
                }
            )
            return ServiceResult.s_Ok(self.__m_layers, "block built")
        except Exception as exc:
            AppLog.s_Failed(exc)
            return ServiceResult.s_Err(f"Block build failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_forward(self, x: Any, training: bool = False) -> Any:
        """Whole-sequence pass [B, C, T] -> [B, C, T] with causal zero left padding."""
        try:
            torch = self.__m_host.m_require("torch")
            padded = torch.nn.functional.pad(x, (self.m_cache_length(), 0))
            return self.__m_apply(padded, x, training)
        except Exception as exc:
            raise RuntimeError(f"Block forward failed: {exc}") from exc
        finally:
            pass

    def m_forward_step(self, x: Any, cache: Any) -> tuple[Any, Any]:
        """One frame [B, C, 1] with its cache [B, C, (k-1)*d]; returns (y, new_cache)."""
        try:
            torch = self.__m_host.m_require("torch")
            window = torch.cat([cache, x], dim=2)
            new_cache = window[:, :, 1:]
            return self.__m_apply(window, x, False), new_cache
        except Exception as exc:
            raise RuntimeError(f"Block step failed: {exc}") from exc
        finally:
            pass

    def __m_apply(self, window: Any, residual: Any, training: bool) -> Any:
        """Depthwise valid conv, pointwise mix, BN, ReLU, dropout and the residual add."""
        try:
            torch = self.__m_host.m_require("torch")
            layers = self.__m_layers
            y = layers["pw"](layers["dw"](window))
            y = torch.relu(layers["bn"](y))
            y = torch.nn.functional.dropout(y, self.__m_dropout, training)
            return y + residual
        except Exception as exc:
            raise RuntimeError(f"Block apply failed: {exc}") from exc
        finally:
            pass
