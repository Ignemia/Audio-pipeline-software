"""ResonantVAD-CNN: input conv, causal residual separable blocks and two sigmoid heads."""

from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate import VadOutputColumn
from tools.vad_training.optional_module_host import OptionalModuleHost
from tools.vad_training.separable_conv_block import SeparableConvBlock
from tools.vad_training.vad_training_constants import VadTrainingConstants


class ResonantVadCnn:
    """Streaming-capable detector (plan 13-002): P(speech) and P(singing) per 20 ms frame.

    The receptive field is 1 + (k - 1) * sum(dilations) frames (61 frames = 1.22 s for the default
    k = 5, dilations 1, 2, 4, 8). State layout of m_forward_step: the block caches, flattened and
    concatenated in block order.
    """

    def __init__(
        self,
        host: OptionalModuleHost,
        channels: int = VadTrainingConstants.DEFAULT_CHANNELS,
        kernel: int = VadTrainingConstants.DEFAULT_KERNEL,
        dilations: tuple[int, ...] = VadTrainingConstants.DEFAULT_DILATIONS,
        dropout: float = VadTrainingConstants.DEFAULT_DROPOUT,
    ) -> None:
        """Store the architecture; m_build creates the torch layers."""
        try:
            self.__m_host: OptionalModuleHost = host
            self.__m_channels: int = channels
            self.__m_kernel: int = kernel
            self.__m_dilations: tuple[int, ...] = dilations
            self.__m_dropout: float = dropout
            self.__m_blocks: list[SeparableConvBlock] = [
                SeparableConvBlock(host, channels, kernel, d) for d in dilations
            ]
            self.__m_container: Any = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize ResonantVadCnn") from exc
        finally:
            pass

    def m_build(self) -> ServiceResult[bool]:
        """Create every layer; an ERROR result when torch is not installed."""
        try:
            res = self.__m_host.m_get_module("torch")
            torch = res.m_get_data()
            if res.m_is_err() or torch is None:
                return ServiceResult.s_Err(res.m_get_message(), StatusCode.ERROR, False)
            nn = torch.nn
            parts: dict[str, Any] = {
                "inp": nn.Conv1d(VadTrainingConstants.N_MELS, self.__m_channels, 1),
                "head": nn.Conv1d(self.__m_channels, len(VadOutputColumn), 1),
            }
            for i, block in enumerate(self.__m_blocks):
                built = block.m_build(self.__m_dropout)
                if built.m_is_err():
                    return ServiceResult.s_Err(built.m_get_message(), StatusCode.ERROR, False)
                parts[f"b{i}"] = built.m_get_data()
            self.__m_container = nn.ModuleDict(parts)
            return ServiceResult.s_Ok(True, "model built")
        except Exception as exc:
            return ServiceResult.s_Err(f"Model build failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_get_config(self) -> dict[str, object]:
        """Return the architecture so a checkpoint can rebuild the identical model."""
        try:
            return {
                VadTrainingConstants.CONFIG_CHANNELS_KEY: self.__m_channels,
                VadTrainingConstants.CONFIG_KERNEL_KEY: self.__m_kernel,
                VadTrainingConstants.CONFIG_DILATIONS_KEY: list(self.__m_dilations),
                VadTrainingConstants.CONFIG_DROPOUT_KEY: self.__m_dropout,
            }
        except Exception:
            return {}
        finally:
            pass

    def m_get_container(self) -> Any:
        """Return the torch ModuleDict (parameters, train/eval, state_dict)."""
        try:
            return self.__m_container
        except Exception:
            return None
        finally:
            pass

    def m_count_parameters(self) -> int:
        """Return the number of trainable parameters."""
        try:
            if self.__m_container is None:
                return 0
            return int(sum(p.numel() for p in self.__m_container.parameters()))
        except Exception:
            return 0
        finally:
            pass

    def m_get_state_size(self) -> int:
        """Return the flattened streaming-state width S."""
        try:
            return self.__m_channels * sum(b.m_cache_length() for b in self.__m_blocks)
        except Exception:
            return 0
        finally:
            pass

    def m_get_receptive_field(self) -> int:
        """Return the receptive field in frames."""
        try:
            return 1 + sum(b.m_cache_length() for b in self.__m_blocks)
        except Exception:
            return 0
        finally:
            pass

    def m_forward(self, x: Any, training: bool = False) -> Any:
        """Sequence pass: features [B, 64, T] -> logits [B, 2, T] (speech, singing)."""
        try:
            h = self.__m_container["inp"](x)
            for block in self.__m_blocks:
                h = block.m_forward(h, training)
            return self.__m_container["head"](h)
        except Exception as exc:
            raise RuntimeError(f"Model forward failed: {exc}") from exc
        finally:
            pass

    def m_forward_step(self, features: Any, state: Any) -> tuple[Any, Any]:
        """One frame: features [B, 64], state [B, S] -> (probs [B, 2], state_out [B, S])."""
        try:
            torch = self.__m_host.m_require("torch")
            h = self.__m_container["inp"](features.unsqueeze(2))
            caches = []
            offset = 0
            for block in self.__m_blocks:
                width = self.__m_channels * block.m_cache_length()
                piece = state[:, offset : offset + width]
                cache = piece.reshape(state.shape[0], self.__m_channels, block.m_cache_length())
                h, new_cache = block.m_forward_step(h, cache)
                caches.append(new_cache.reshape(state.shape[0], width))
                offset += width
            probs = torch.sigmoid(self.__m_container["head"](h)).squeeze(2)
            return probs, torch.cat(caches, dim=1)
        except Exception as exc:
            raise RuntimeError(f"Model step failed: {exc}") from exc
        finally:
            pass
