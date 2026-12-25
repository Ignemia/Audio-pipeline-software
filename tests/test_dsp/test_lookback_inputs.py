"""Lookback inputs: the formula, no allocation, the same in training and in the app."""

import json
import tracemalloc
from pathlib import Path

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import (
    FormantDetector,
    LookbackInputs,
    LookbackNetwork,
    SpeechNetworkWeights,
)
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_feature_store import FormantFeatureStore


class TestLookbackInputs:
    """A held note moves little, a spoken word much."""

    @staticmethod
    def c_Weights(times: tuple[float, ...]) -> SpeechNetworkWeights:
        """A network whose outputs are single inputs."""
        try:
            inputs, count = LookbackInputs.s_Count(len(times)), N.OUTPUT_COUNT
            weights = np.zeros((count, inputs + count))
            weights[np.arange(count), np.arange(count) * 3 % inputs] = 0.5
            return SpeechNetworkWeights(
                np.zeros(inputs), np.ones(inputs), np.zeros(count), weights, np.zeros(count),
                np.ones(count), count, None, times,
            )
        except Exception:
            raise
        finally:
            pass

    def test_formula(self) -> None:
        """average += k (band - average); movement += k (|band - before| - movement)."""
        try:
            sound = np.random.default_rng(1).normal(0.0, 1.0, (40, N.INPUT_COUNT))
            lookback, inputs = LookbackInputs((200.0,)), np.zeros(LookbackInputs.s_Count(1))
            average, movement, before = sound[0].copy(), np.zeros(N.INPUT_COUNT), sound[0]
            for hop in sound:
                average += 0.1 * (hop - average)
                movement += 0.1 * (np.abs(hop - before) - movement)
                before = hop
                inputs[: N.INPUT_COUNT] = hop
                assert lookback.m_step(inputs)
                assert np.allclose(inputs[16:32], average) and np.allclose(inputs[32:], movement)
            assert lookback.m_reset()
            inputs[: N.INPUT_COUNT] = 3.0
            assert lookback.m_step(inputs) and np.allclose(inputs[16:32], 3.0)
            assert not inputs[32:].any()
        except Exception:
            raise
        finally:
            pass

    def test_training_and_app_agree(self, tmp_path: Path) -> None:
        """The cached scenes get exactly the inputs that the app works out hop by hop."""
        try:
            sound = np.random.default_rng(2).normal(0.0, 1.0, (3, 50, N.INPUT_COUNT))
            np.savez(tmp_path / "features_dev.npz", features=sound.astype(np.float32),
                     labels=np.zeros((3, 50), dtype=np.int8), bands=np.zeros((3, 10)))
            times = (100.0, 800.0)
            data = FormantFeatureStore(tmp_path, lookback_ms=times).m_get("dev").m_get_data()
            assert data is not None and data[0].shape == (3, 50, 80)
            network, out = LookbackNetwork(self.c_Weights(times)), np.zeros(N.OUTPUT_COUNT)
            for hop in range(50):
                assert network.m_step_into(sound[1, hop].astype(np.float32), out)
                asked = np.arange(N.OUTPUT_COUNT) * 3 % 80
                assert np.allclose(out, np.tanh(0.5 * data[0][1, hop, asked]), atol=1e-5)
        except Exception:
            raise
        finally:
            pass

    def test_no_memory_is_allocated(self) -> None:
        """A step in the audio path leaves the heap as it was."""
        try:
            lookback, inputs = LookbackInputs((200.0, 400.0)), np.ones(LookbackInputs.s_Count(2))
            for _ in range(5):
                lookback.m_step(inputs)
            tracemalloc.start()
            before = tracemalloc.take_snapshot()
            for _ in range(200):
                lookback.m_step(inputs)
            after = tracemalloc.take_snapshot()
            grown = sum(entry.size_diff for entry in after.compare_to(before, "filename")
                        if "lookback_inputs" in entry.traceback[0].filename)
            assert grown < 4096
        except Exception:
            raise
        finally:
            tracemalloc.stop()

    def test_model_files(self, tmp_path: Path) -> None:
        """Schema 4 carries the times; the old files still load; a wrong count is refused."""
        try:
            for times, schema in (((), N.SCHEMA_VERSION), ((400.0,), N.SCHEMA_LOOKBACK)):
                weights = self.c_Weights(times)
                path = tmp_path / f"model{schema}.json"
                path.write_text(json.dumps({
                    N.KEY_SCHEMA: schema, N.KEY_METADATA: {},
                    N.KEY_NETWORKS: {N.MAIN_NETWORK: weights.m_to_dict()},
                }), encoding="utf-8")
                again = SpeechNetworkWeights.s_FromDict(weights.m_to_dict()).m_get_data()
                assert again is not None and again.m_lookback_ms == times
                loaded = FormantDetector().m_load(str(path))
                assert loaded.m_is_ok(), loaded.m_get_message()
            wrong = {**weights.m_to_dict(), "lookback_ms": [100.0, 200.0]}
            assert SpeechNetworkWeights.s_FromDict(wrong).m_is_err()
            with pytest.raises(ValueError, match="outside the limits"):
                LookbackInputs((N.LOOKBACK_MOST_MS + 1.0,))
        except Exception:
            raise
        finally:
            pass
