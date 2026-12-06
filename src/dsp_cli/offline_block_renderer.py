"""Streams a clip through a DSP node in fixed blocks, one independent node instance per channel."""

from collections.abc import Callable

import numpy as np

from src.dsp_cli.constants import CliConstants
from src.dsp_cli.models import AudioClip, RenderResult, SampleArrayFactory
from src.dsp_core import AudioNode, DspBaseConstants, IReferenceAwareNode, ServiceResult, StatusCode


class OfflineBlockRenderer:
    """Renders audio offline with the same block-by-block call pattern as the live pipeline."""

    @classmethod
    def render(
        cls,
        node_factory: Callable[[], AudioNode],
        clip: AudioClip,
        reference: AudioClip | None,
        block: int,
    ) -> ServiceResult:
        """Return ServiceResult[RenderResult]; output length equals input length."""
        rate = clip.sample_rate
        if not DspBaseConstants.MIN_SAMPLE_RATE <= rate <= DspBaseConstants.MAX_SAMPLE_RATE:
            return ServiceResult.s_Err(
                f"{CliConstants.MSG_RATE_UNSUPPORTED}: {rate} Hz", code=StatusCode.INVALID_PARAMETER
            )
        ref_mono = None
        if reference is not None:
            if reference.sample_rate != rate:
                return ServiceResult.s_Err(
                    CliConstants.MSG_REF_RATE_MISMATCH, code=StatusCode.INVALID_PARAMETER
                )
            ref_mono = cls._fit_reference(reference, clip.get_frames())
        warnings: list = []
        out_channels: list = []
        telemetry: list = []
        for index, channel in enumerate(clip.channels):
            node = node_factory()
            if index == 0:
                cls._collect_warnings(node, ref_mono is not None, warnings)
            res = cls._render_channel(node, channel, ref_mono, block)
            if res.m_is_err():
                return res
            out_channels.append(res.m_get_data())
            telemetry.append(node.m_get_telemetry().m_to_dict())
        return ServiceResult.s_Ok(RenderResult(AudioClip(rate, out_channels), telemetry, warnings))

    @classmethod
    def _collect_warnings(cls, node: AudioNode, has_ref: bool, warnings: list) -> bool:
        """Add reference/bypass warnings once per run."""
        aware = isinstance(node, IReferenceAwareNode)
        if aware and not has_ref:
            warnings.append(CliConstants.MSG_REF_MISSING_WARNING)
        if has_ref and not aware:
            warnings.append(CliConstants.MSG_REF_UNUSED_WARNING)
        if not node.m_is_enabled():
            warnings.append(CliConstants.MSG_BYPASSED_WARNING)
        return True

    @classmethod
    def _fit_reference(cls, reference: AudioClip, frames: int) -> np.ndarray:
        """Downmix reference to mono and trim or zero-pad to the input length."""
        mono = np.mean(np.stack(reference.channels, axis=0), axis=0).astype(np.float32)
        fitted = SampleArrayFactory.zeros(frames)
        count = min(frames, mono.shape[0])
        fitted[:count] = mono[:count]
        return fitted

    @classmethod
    def _render_channel(
        cls, node: AudioNode, channel: np.ndarray, ref: np.ndarray | None, block: int
    ) -> ServiceResult:
        """Process one channel block by block; zero-pad the last block then trim."""
        frames = int(channel.shape[0])
        padded_len = ((frames + block - 1) // block) * block
        src = SampleArrayFactory.zeros(padded_len)
        src[:frames] = channel
        ref_src = None
        if ref is not None:
            ref_src = SampleArrayFactory.zeros(padded_len)
            ref_src[:frames] = ref
        out = SampleArrayFactory.zeros(padded_len)
        ref_node = node if isinstance(node, IReferenceAwareNode) else None
        for start in range(0, padded_len, block):
            if ref_src is not None and ref_node is not None:
                ref_node.m_set_reference_buffer(ref_src[start : start + block].copy(), True)
            out[start : start + block] = node.m_process(src[start : start + block].copy())
        if not np.all(np.isfinite(out)):
            return ServiceResult.s_Err(CliConstants.MSG_NON_FINITE, code=StatusCode.ERROR)
        return ServiceResult.s_Ok(out[:frames].copy())
