"""Hand-made formant models: activation follows the mean band level, bands are fixed."""

import json
from pathlib import Path

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants, SpeechNetworkWeights


class FormantModelFactory:
    """Builds small valid networks without any training."""

    @staticmethod
    def s_LevelNetwork(threshold: float = 2.0) -> SpeechNetworkWeights:
        """Return a one-layer network: Open is positive when the bands average > threshold."""
        try:
            inputs, outputs = FormantVadConstants.INPUT_COUNT, FormantVadConstants.OUTPUT_COUNT
            weights = np.zeros((outputs, inputs + outputs))
            weights[0, :inputs] = 1.0 / inputs
            bias = np.zeros(outputs)
            first = FormantVadConstants.BAND_FIRST
            bias[FormantVadConstants.OPEN] = -threshold
            bias[first : first + 6] = (0.0, 0.0, 0.1, -0.1, 0.2, -0.2)
            return SpeechNetworkWeights(
                np.zeros(inputs),
                np.ones(inputs),
                np.zeros(outputs, dtype=np.intp),
                weights,
                bias,
                np.ones(outputs),
                outputs,
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Document(network: SpeechNetworkWeights | None = None) -> dict[str, object]:
        """Return a complete model document."""
        try:
            chosen = network if network is not None else FormantModelFactory.s_LevelNetwork()
            return {
                FormantVadConstants.KEY_SCHEMA: FormantVadConstants.SCHEMA_VERSION,
                FormantVadConstants.KEY_METADATA: {"run": "hand-made test model"},
                FormantVadConstants.KEY_NETWORKS: {
                    FormantVadConstants.MAIN_NETWORK: chosen.m_to_dict()
                },
            }
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Write(path: Path, network: SpeechNetworkWeights | None = None) -> str:
        """Write a model file and return its path."""
        try:
            path.write_text(json.dumps(FormantModelFactory.s_Document(network)), encoding="utf-8")
            return str(path)
        except Exception:
            raise
        finally:
            pass
