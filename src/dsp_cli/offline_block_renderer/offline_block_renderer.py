"""Streams a clip through a DSP node in fixed blocks, one instance per channel."""

from collections.abc import Callable

import numpy as np

from src.dsp_cli.audio_clip import AudioClip
from src.dsp_cli.cli_constants import CliConstants
from src.dsp_cli.render_result import RenderResult
from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    IFixedModelNode,
    IReferenceAwareNode,
    SampleRateRange,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import AudioFormatAdapter, LevelMeter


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
            if not SampleRateRange.s_Contains(rate):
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
            warnings: list[str] = []  # alike for every channel, so taken from the first
            out_channels: list[np.ndarray] = []
            telemetry: list[dict[str, object]] = []
            for index, channel in enumerate(clip.m_channels):
                node = node_factory()
                if isinstance(node, IFixedModelNode) and node.m_is_enabled():
                    loaded = node.m_load_engine()
                    if loaded.m_is_err():
                        return loaded.m_as_error()
                if index == 0:
                    warnings = OfflineBlockRenderer.c_CollectWarnings(node, ref_mono is not None)
                res = OfflineBlockRenderer.c_RenderChannel(node, channel, ref_mono, block)
                data = res.m_get_data()
                if res.m_is_err() or data is None:
                    return res.m_as_error()
                fault = node.m_get_fault_state()
                if fault.m_get_total_failures() > 0:  # m_process gave those blocks back dry
                    return ServiceResult.s_Err(
                        f"{CliConstants.MSG_NODE_FAILED}: {fault.m_get_total_failures()} blocks, "
                        f"last: {fault.m_get_last_error()}",
                        code=StatusCode.ERROR,
                    )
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
    def c_CollectWarnings(node: AudioNode, has_ref: bool) -> list[str]:
        """Return the reference and bypass warnings of a run."""
        try:
            warnings: list[str] = []
            aware = isinstance(node, IReferenceAwareNode)
            if aware and not has_ref:
                warnings.append(CliConstants.MSG_REF_MISSING_WARNING)
            if has_ref and not aware:
                warnings.append(CliConstants.MSG_REF_UNUSED_WARNING)
            if not node.m_is_enabled():
                warnings.append(CliConstants.MSG_BYPASSED_WARNING)
            return warnings
        except Exception as exc:
            raise RuntimeError("Failed to collect the run warnings") from exc
        finally:
            pass

    @staticmethod
    def c_FitReference(reference: AudioClip, frames: int) -> np.ndarray:
        """Downmix reference to mono and trim or zero-pad to input length."""
        try:
            mono = AudioFormatAdapter.s_ToFloat32Mono(np.stack(reference.m_channels, axis=1))
            fitted = np.zeros(frames, dtype=np.float32)
            count = min(frames, mono.shape[0])
            fitted[:count] = mono[:count]
            return fitted
        except Exception as exc:  # silence here would run the node without its reference
            raise RuntimeError(f"The reference could not be mixed down: {exc}") from exc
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
            src = np.zeros(padded_len, dtype=np.float32)
            src[:frames] = channel
            ref_src = None
            if ref is not None:
                ref_src = np.zeros(padded_len, dtype=np.float32)
                ref_src[:frames] = ref
            out = np.zeros(padded_len, dtype=np.float32)
            ref_node = node if isinstance(node, IReferenceAwareNode) else None
            for start in range(0, padded_len, block):
                if ref_src is not None and ref_node is not None:
                    far_end = ref_src[start : start + block].copy()
                    peak = LevelMeter.s_Peak(far_end)  # silence and padding are no signal
                    ref_node.m_set_reference_buffer(
                        far_end, has_signal=peak > DspBaseConstants.REFERENCE_SIGNAL_PEAK
                    )
                out[start : start + block] = node.m_process(src[start : start + block].copy())
            if not np.all(np.isfinite(out)):
                return ServiceResult.s_Err(CliConstants.MSG_NON_FINITE, code=StatusCode.ERROR)
            return ServiceResult.s_Ok(out[:frames].copy())
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass

