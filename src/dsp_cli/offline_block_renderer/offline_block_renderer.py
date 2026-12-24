"""Streams a clip through a DSP node in fixed blocks, one instance per channel."""

from collections.abc import Callable

import numpy as np

from src.dsp_cli.audio_clip import AudioClip
from src.dsp_cli.cli_constants import CliConstants
from src.dsp_cli.render_result import RenderResult
from src.dsp_cli.sample_array_factory import SampleArrayFactory
from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    IFixedModelNode,
    IReferenceAwareNode,
    ServiceResult,
    StatusCode,
)


class OfflineBlockRenderer:
    """Renders audio offline with the same block-by-block call pattern as live."""

    @staticmethod
    def s_Render(
        node_factory: Callable[[], AudioNode],
        clip: AudioClip,
        reference: AudioClip | None,
        block: int,
    ) -> ServiceResult[RenderResult]:
        """Return ServiceResult[RenderResult]; output length equals input length."""
        try:
            rate = clip.m_sample_rate
            if not DspBaseConstants.MIN_SAMPLE_RATE <= rate <= DspBaseConstants.MAX_SAMPLE_RATE:
                return ServiceResult.s_Err(
                    f"{CliConstants.MSG_RATE_UNSUPPORTED}: {rate} Hz",
                    code=StatusCode.INVALID_PARAMETER,
                )
            ref_mono = None
            if reference is not None:
                if reference.m_sample_rate != rate:
                    return ServiceResult.s_Err(
                        CliConstants.MSG_REF_RATE_MISMATCH, code=StatusCode.INVALID_PARAMETER
                    )
                ref_mono = OfflineBlockRenderer.c_FitReference(reference, clip.m_get_frames())
            warnings: list[str] = []
            out_channels: list[np.ndarray] = []
            telemetry: list[dict[str, object]] = []
            for index, channel in enumerate(clip.m_channels):
                node = node_factory()
                if isinstance(node, IFixedModelNode) and node.m_is_enabled():
                    loaded = node.m_load_engine()
                    if loaded.m_is_err():
                        return ServiceResult.s_Err(loaded.m_get_message(), loaded.m_get_code())
                if index == 0:
                    OfflineBlockRenderer.c_CollectWarnings(node, ref_mono is not None, warnings)
                res = OfflineBlockRenderer.c_RenderChannel(node, channel, ref_mono, block)
                data = res.m_get_data()
                if res.m_is_err() or data is None:
                    return ServiceResult.s_Err(res.m_get_message(), code=res.m_get_code())
                out_channels.append(data)
                telemetry.append(node.m_get_telemetry().m_to_dict())
            return ServiceResult.s_Ok(
                RenderResult(AudioClip(rate, out_channels), telemetry, warnings)
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_CollectWarnings(node: AudioNode, has_ref: bool, warnings: list[str]) -> bool:
        """Add reference/bypass warnings once per run."""
        try:
            aware = isinstance(node, IReferenceAwareNode)
            if aware and not has_ref:
                warnings.append(CliConstants.MSG_REF_MISSING_WARNING)
            if has_ref and not aware:
                warnings.append(CliConstants.MSG_REF_UNUSED_WARNING)
            if not node.m_is_enabled():
                warnings.append(CliConstants.MSG_BYPASSED_WARNING)
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_FitReference(reference: AudioClip, frames: int) -> np.ndarray:
        """Downmix reference to mono and trim or zero-pad to input length."""
        try:
            mono = np.mean(np.stack(reference.m_channels, axis=0), axis=0).astype(np.float32)
            fitted = SampleArrayFactory.s_Zeros(frames)
            count = min(frames, mono.shape[0])
            fitted[:count] = mono[:count]
            return fitted
        except Exception:
            return SampleArrayFactory.s_Zeros(frames)
        finally:
            pass

    @staticmethod
    def c_RenderChannel(
        node: AudioNode,
        channel: np.ndarray,
        ref: np.ndarray | None,
        block: int,
    ) -> ServiceResult[np.ndarray]:
        """Process one channel block by block; zero-pad the last block then trim."""
        try:
            frames = int(channel.shape[0])
            padded_len = ((frames + block - 1) // block) * block
            src = SampleArrayFactory.s_Zeros(padded_len)
            src[:frames] = channel
            ref_src = None
            if ref is not None:
                ref_src = SampleArrayFactory.s_Zeros(padded_len)
                ref_src[:frames] = ref
            out = SampleArrayFactory.s_Zeros(padded_len)
            ref_node = node if isinstance(node, IReferenceAwareNode) else None
            for start in range(0, padded_len, block):
                if ref_src is not None and ref_node is not None:
                    ref_node.m_set_reference_buffer(ref_src[start : start + block].copy(), True)
                out[start : start + block] = node.m_process(src[start : start + block].copy())
            if not np.all(np.isfinite(out)):
                return ServiceResult.s_Err(CliConstants.MSG_NON_FINITE, code=StatusCode.ERROR)
            return ServiceResult.s_Ok(out[:frames].copy())
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

