"""Builds VAD runners and the signals and scores their tests share."""

import importlib.util
from typing import Any

import numpy as np
import pytest

from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants


class VadRunnerFixtures:
    """Runner construction and 16 kHz fixtures shared by the runner / benchmark tests."""

    @staticmethod
    def s_Make(backend: str, model_path: str = "") -> Any:
        """Create a runner through VadRunnerFactory or skip (absent code / model / onnxruntime)."""
        try:
            factory = M13PlanLoader.s_Require(
                SpeechGateTestConstants.MODULE_NODES, "VadRunnerFactory"
            )
            ids = M13PlanLoader.s_Require(SpeechGateTestConstants.MODULE_NODES, "VadBackendId")
            if (
                backend == SpeechGateTestConstants.BACKEND_SILERO
                and importlib.util.find_spec("onnxruntime") is None
            ):
                pytest.skip("onnxruntime not installed")
            res = factory.s_Create(ids.s_TryFromStr(backend), model_path)
            if res.m_is_err():
                pytest.skip(f"backend {backend} unavailable: {res.m_get_message()}")
            return res.m_get_data()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Speechlike(
        seconds: float = 3.0, rate: int = SpeechGateTestConstants.MODEL_RATE, seed: int = 7
    ) -> np.ndarray:
        """Harmonic (f0 = 140 Hz, 20 harmonics) source with 4 Hz syllabic modulation + formant."""
        try:
            rng = np.random.default_rng(seed)
            t = np.arange(int(seconds * rate), dtype=np.float64) / rate
            sig = np.zeros_like(t)
            for h in range(1, 21):
                sig += np.sin(2.0 * np.pi * 140.0 * h * t + rng.uniform(0, 6.28)) / h
            env = 0.5 * (1.0 + np.sin(2.0 * np.pi * 4.0 * t - 1.0)) ** 2
            return (0.25 * sig * env / np.max(np.abs(sig))).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_NoiseAndClicks(
        seconds: float = 3.0, rate: int = SpeechGateTestConstants.MODEL_RATE, seed: int = 11
    ) -> np.ndarray:
        """Broadband noise at -35 dBFS with 12 ms keyboard-like clicks every 250 ms."""
        try:
            rng = np.random.default_rng(seed)
            n = int(seconds * rate)
            sig = (0.018 * rng.standard_normal(n)).astype(np.float32)
            width = int(0.012 * rate)
            for start in range(rate // 4, n - width, rate // 4):
                sig[start : start + width] += (
                    0.5 * rng.standard_normal(width) * np.hanning(width)
                ).astype(np.float32)
            return sig
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Probabilities(runner: Any, sig: np.ndarray) -> np.ndarray:
        """Run the runner over consecutive hops and return P(speech) per hop."""
        try:
            hop = runner.m_get_hop_samples()
            out = np.zeros(2, dtype=np.float32)
            probs = []
            for i in range(0, sig.shape[0] - hop + 1, hop):
                runner.m_infer_into(np.ascontiguousarray(sig[i : i + hop]), out)
                probs.append(float(out[0]))
            return np.asarray(probs, dtype=np.float32)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Auc(pos: np.ndarray, neg: np.ndarray) -> float:
        """Rank-based ROC area for positive vs negative scores."""
        try:
            scores = np.concatenate((pos, neg))
            ranks = scores.argsort().argsort().astype(np.float64) + 1.0
            n_p, n_n = pos.shape[0], neg.shape[0]
            return float((ranks[:n_p].sum() - n_p * (n_p + 1) / 2.0) / (n_p * n_n))
        except Exception:
            raise
        finally:
            pass
