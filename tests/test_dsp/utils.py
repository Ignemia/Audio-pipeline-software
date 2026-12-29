"""Shared Capital_Snake_Case utilities for tests/test_dsp."""

import math
from collections.abc import Callable

import numpy as np

from src.dsp_core import AudioNode

# A voice may lose or gain this much on its way through the echo canceller.
VOICE_TOLERANCE_DB = 3.0


def Dsp_Set_Node_Params(node: AudioNode, table: dict[str, object]) -> AudioNode:
    """Set every parameter of the table and fail on a refused value or an unknown key."""
    try:
        for key, value in table.items():
            assert key in node.m_get_all_parameters(), f"{key} is not a parameter of the node"
            result = node.m_set_parameter(key, value)
            assert result.m_is_ok(), f"{key}={value!r}: {result.m_get_message()}"
        return node
    except Exception:
        raise
    finally:
        pass


def Aec_Make_Far_End_Signal(num_samples: int, seed: int = 42) -> np.ndarray:
    """Synthesize speech-like modulated broadband excitation for AEC tests."""
    try:
        rng = np.random.default_rng(seed)
        t = np.arange(num_samples, dtype=np.float32) / 48000.0
        env = 0.5 + 0.5 * np.sin(2.0 * math.pi * 3.2 * t)
        noise = rng.normal(0.0, 0.25, size=num_samples).astype(np.float32)
        harm = 0.2 * np.sin(2.0 * math.pi * 240.0 * t) + 0.1 * np.sin(2.0 * math.pi * 680.0 * t)
        return ((noise + harm) * env).astype(np.float32)
    except Exception:
        raise
    finally:
        pass


def Aec_Apply_Sparse_Rir(ref: np.ndarray, delay_samples: int = 5280) -> np.ndarray:
    """Convolve far-end reference with a sparse delayed room impulse response."""
    try:
        h_len = delay_samples + 400
        h = np.zeros(h_len, dtype=np.float32)
        h[delay_samples] = 0.55
        h[delay_samples + 95] = -0.22
        h[delay_samples + 210] = 0.12
        conv = np.convolve(ref, h)[: len(ref)]
        return conv.astype(np.float32)
    except Exception:
        raise
    finally:
        pass


def Dsp_Voice_Gain_Db(out: np.ndarray, voice: np.ndarray, delay: int, start: int) -> float:
    """How loud the voice is in out after sample start, compared with the voice itself.

    out is delay samples later than voice. Only the part of out that follows the voice counts, so
    silence gives a very low level, and echo or noise next to the voice do not make up for it.
    """
    try:
        length = min(out.shape[0] - delay, voice.shape[0])
        wanted = voice[start:length].astype(np.float64)
        heard = out[start + delay : length + delay].astype(np.float64)
        gain = float(np.dot(heard, wanted) / np.dot(wanted, wanted))
        return 20.0 * math.log10(max(gain, 1e-9))
    except Exception:
        raise
    finally:
        pass


def Aec_Run_Speaker_Loop(
    source: np.ndarray,
    sample_rate: int,
    block: int,
    process_block: Callable[[np.ndarray, np.ndarray, bool], np.ndarray],
) -> np.ndarray:
    """Play the chain output back into the mic over a monitor delay and a synthetic room.

    process_block(mic, ref, has_ref) returns the speaker block.
    """
    try:
        rir_len = int(0.08 * sample_rate)
        rir = np.zeros(rir_len, dtype=np.float32)
        d_air = int(0.010 * sample_rate)
        rng = np.random.default_rng(42)
        t_dec = np.arange(rir_len - d_air, dtype=np.float32) / float(sample_rate)
        rir[d_air] = 1.0
        rir[d_air + 1 :] = (
            rng.standard_normal(rir_len - d_air - 1).astype(np.float32)
            * 0.18
            * np.exp(-6.9078 * t_dec[1:] / 0.30).astype(np.float32)
        )
        rir *= 0.85 / (float(np.sqrt(np.sum(rir**2))) + 1e-12)

        mon_delay = int(0.085 * sample_rate)
        n_blocks = len(source) // block
        out_sig = np.zeros(n_blocks * block, dtype=np.float32)
        spk_hist = np.zeros(n_blocks * block + mon_delay + rir_len + 1024, dtype=np.float32)

        for b_idx in range(n_blocks):
            s0, s1 = b_idx * block, (b_idx + 1) * block
            mic = source[s0:s1].copy()
            start_i = max(0, s0 - rir_len + 1)
            seg = spk_hist[start_i:s1]
            if seg.size > 0 and np.any(seg):
                conv = np.convolve(seg, rir, mode="full")
                off = s0 - start_i
                mic = np.clip(mic + conv[off : off + block].astype(np.float32), -1.0, 1.0)
            ref = spk_hist[s0:s1]
            has_ref = float(np.max(np.abs(ref))) > 1e-4

            y = process_block(mic, ref, has_ref)
            out_sig[s0:s1] = y
            spk_hist[s0 + mon_delay : s1 + mon_delay] = y
        return out_sig
    except Exception:
        raise
    finally:
        pass
