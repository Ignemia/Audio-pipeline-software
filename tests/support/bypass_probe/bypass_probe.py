"""Runs real catalog nodes through a bypass and scores what is heard (KD-021 method)."""

import numpy as np
from scipy import signal

from src.dsp_core import AudioNode, IReferenceAwareNode, NodeConfigMode, NodeIds
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog
from tests.support.bypass_test_constants import BypassTestConstants
from tests.support.denoise_harness import DenoiseHarness
from tests.support.fake_denoise_engine import FakeDenoiseEngine
from tests.support.fake_denoise_engine_factory import FakeDenoiseEngineFactory
from tests.support.hpf_click_meter import HpfClickMeter


class BypassProbe:
    """Node factory, switched runs and signals shared by all bypass tests."""

    @staticmethod
    def s_Node(
        node_id: str, params: dict[str, object], fs: int = BypassTestConstants.FS
    ) -> AudioNode:
        """Build a catalog node in Advanced mode with params applied.

        AI Denoise gets a loaded fake engine; without one it has no delayed path to fade.
        """
        try:
            if node_id == NodeIds.DENOISE:
                factory = FakeDenoiseEngineFactory(FakeDenoiseEngine())
                return DenoiseHarness.s_Make(factory, params, fs)
            classes = {e.m_meta.m_node_id: e.m_node_class for e in DefaultNodeCatalog.s_Entries()}
            node = classes[node_id](node_id=node_id, name=node_id, sample_rate=fs)
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            assert node.m_apply_parameter_batch(params).m_is_ok()
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_RunSwitched(
        node: AudioNode,
        x: np.ndarray,
        block: int,
        switches: dict[int, bool],
        reference: np.ndarray | None = None,
    ) -> np.ndarray:
        """Process x in blocks; switches maps a block index to the new enabled state."""
        try:
            ref = np.zeros_like(x) if reference is None else reference

            def on_block(i: int) -> bool:
                """Apply a switch and hand the AEC its reference before block i."""
                if i in switches:
                    assert node.m_set_enabled(switches[i])
                if isinstance(node, IReferenceAwareNode):
                    chunk = ref[i * block : (i + 1) * block]
                    node.m_set_reference_buffer(chunk, reference is not None)
                return True

            return HpfClickMeter.s_RunBlocks(node.m_process, x, block, on_block)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Blocks(seconds: float, block: int, fs: int = BypassTestConstants.FS) -> int:
        """Return how many whole blocks cover seconds."""
        try:
            return max(1, round(seconds * fs / block))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_ClickDbfs(y: np.ndarray, start: int, end: int, fs: int = BypassTestConstants.FS) -> float:
        """Peak above 1 kHz of y[start:end] in dBFS (the input holds nothing above 150 Hz)."""
        try:
            return HpfClickMeter.s_HfClickDbfs(y[:end], fs, BypassTestConstants.CLICK_HF_HZ, start)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_SwitchClicks(
        node: AudioNode, block: int, phase: int, with_speaker: bool = False
    ) -> tuple[float, float]:
        """Warm, bypass and resume under a loud 40 + 150 Hz tone; return click off and on.

        with_speaker plays the s_EchoPair speaker signal as the reference. The microphone holds
        no echo of it: an echo passed through during the bypass would count as a click.
        """
        try:
            off = BypassProbe.s_Blocks(BypassTestConstants.WARM_S, block)
            on = off + BypassProbe.s_Blocks(BypassTestConstants.BYPASS_S, block)
            total = (on + BypassProbe.s_Blocks(BypassTestConstants.RESUME_S, block)) * block
            x = HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, total, phase, BypassTestConstants.PHASES
            )
            ref = BypassProbe.s_EchoPair(total)[0] if with_speaker else None
            y = BypassProbe.s_RunSwitched(node, x, block, {off: False, on: True}, ref)
            return (
                BypassProbe.s_ClickDbfs(y, off * block, on * block),
                BypassProbe.s_ClickDbfs(y, on * block, total),
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_SilentResumePeak(node: AudioNode, block: int) -> float:
        """Warm with a loud tone, bypass, then resume into silence; return the output peak."""
        try:
            off = BypassProbe.s_Blocks(BypassTestConstants.WARM_S, block)
            on = off + BypassProbe.s_Blocks(BypassTestConstants.BYPASS_S, block)
            total = (on + BypassProbe.s_Blocks(BypassTestConstants.RESUME_S, block)) * block
            x = HpfClickMeter.s_LowBandSignal(
                BypassTestConstants.FS, total, 1, BypassTestConstants.PHASES
            )
            x[off * block :] = 0.0
            y = BypassProbe.s_RunSwitched(node, x, block, {off: False, on: True})
            return float(np.max(np.abs(y[on * block :])))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Speech(count: int, fs: int = BypassTestConstants.FS) -> np.ndarray:
        """Return a steady voiced sound: SPEECH_HARMONICS harmonics of SPEECH_F0_HZ."""
        try:
            t = np.arange(count, dtype=np.float64) / fs
            x = np.zeros(count, dtype=np.float64)
            for k in range(1, BypassTestConstants.SPEECH_HARMONICS + 1):
                x += np.sin(2.0 * np.pi * BypassTestConstants.SPEECH_F0_HZ * k * t) / k
            return (BypassTestConstants.SPEECH_AMP * x).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_MinFrameRatio(y: np.ndarray, x: np.ndarray, fs: int = BypassTestConstants.FS) -> float:
        """Return the lowest per-frame RMS of y relative to the mean RMS of x."""
        try:
            size = round(BypassTestConstants.FRAME_MS * fs / 1000.0)
            count = y.shape[0] // size
            frames = np.sqrt(np.mean(y[: count * size].reshape(count, size) ** 2, axis=1))
            return float(np.min(frames) / np.sqrt(np.mean(x.astype(np.float64) ** 2)))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_EchoPair(count: int, fs: int = BypassTestConstants.FS) -> tuple[np.ndarray, np.ndarray]:
        """Return (speaker reference, microphone echo) through a delayed, decaying room."""
        try:
            rng = np.random.default_rng(BypassTestConstants.ECHO_SEED)
            band = signal.butter(2, [150, 6000], "band", fs=fs, output="sos")
            ref = np.asarray(signal.sosfilt(band, rng.standard_normal(count))) * 0.25
            room = np.zeros(4096, dtype=np.float64)
            room[0] = 0.5
            room[200:4000] += rng.standard_normal(3800) * np.exp(-np.arange(3800) / 700) * 0.03
            delayed = np.concatenate([np.zeros(BypassTestConstants.ECHO_DELAY), ref])
            mic = signal.fftconvolve(delayed, room)[:count]
            return ref.astype(np.float32), mic.astype(np.float32)
        except Exception:
            raise
        finally:
            pass
