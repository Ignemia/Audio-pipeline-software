"""Checked contents of one network in the model file."""

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.formant_vad.formant_vad_constants import FormantVadConstants as K


class SpeechNetworkWeights:
    """Arrays of one evolved network, validated before anything runs on them.

    Nodes are sorted by layer and the outputs are the last nodes, all in the last layer. Column c
    of the weight matrix is feature c for c < inputs, else node c - inputs; 0 means no link.
    """

    KEY_MEAN: str = "mean"
    KEY_STD: str = "std"
    KEY_LAYERS: str = "layers"
    KEY_BIAS: str = "bias"
    KEY_LEAK: str = "leak"
    KEY_OUTPUTS: str = "outputs"
    KEY_LINKS: str = "links"  # [target node, source column, weight]

    def __init__(
        self,
        mean: np.ndarray,
        std: np.ndarray,
        layers: np.ndarray,
        weights: np.ndarray,
        bias: np.ndarray,
        leak: np.ndarray,
        output_count: int,
    ) -> None:
        """Store the arrays; raises ValueError when they do not form a valid network."""
        try:
            self.m_mean: np.ndarray = np.asarray(mean, dtype=np.float64)
            self.m_std: np.ndarray = np.asarray(std, dtype=np.float64)
            self.m_layers: np.ndarray = np.asarray(layers, dtype=np.intp)
            self.m_weights: np.ndarray = np.asarray(weights, dtype=np.float64)
            self.m_bias: np.ndarray = np.asarray(bias, dtype=np.float64)
            self.m_leak: np.ndarray = np.asarray(leak, dtype=np.float64)
            self.m_output_count: int = output_count
            problem = self.__m_find_problem()
            if problem:
                raise ValueError(problem)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"unusable network arrays: {exc}") from exc
        finally:
            pass

    def __m_find_problem(self) -> str:
        """Return what is wrong with the arrays, or an empty string."""
        try:
            nodes, inputs = self.m_layers.shape[0], self.m_mean.shape[0]
            if not 1 <= nodes <= K.MAX_NODES or not 1 <= inputs <= K.MAX_NODES:
                return f"{nodes} nodes and {inputs} inputs are outside the limits"
            if self.m_std.shape != (inputs,) or self.m_weights.shape != (nodes, inputs + nodes):
                return "feature or weight arrays have the wrong shape"
            if self.m_bias.shape != (nodes,) or self.m_leak.shape != (nodes,):
                return "bias or leak arrays have the wrong shape"
            for array in (self.m_mean, self.m_std, self.m_weights, self.m_bias, self.m_leak):
                if not np.isfinite(array).all():
                    return "a value is not finite"
            if (self.m_std <= 0.0).any():
                return "a feature deviation is not positive"
            if (self.m_leak <= 0.0).any() or (self.m_leak > 1.0).any():
                return "a leak is outside (0, 1]"
            if (np.diff(self.m_layers) < 0).any() or self.m_layers[0] < 0:
                return "nodes are not sorted by layer"
            if self.m_layers[-1] >= K.MAX_LAYERS:
                return f"more than {K.MAX_LAYERS} layers"
            if not 1 <= self.m_output_count <= nodes:
                return "invalid number of outputs"
            if (self.m_layers[-self.m_output_count :] != self.m_layers[-1]).any():
                return "an output is not in the last layer"
            return ""
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: object) -> ServiceResult["SpeechNetworkWeights"]:
        """Build a network from its JSON form; every defect is an error result."""
        try:
            keys = SpeechNetworkWeights
            if not isinstance(raw, dict):
                return ServiceResult.s_Err(K.MSG_MODEL_INVALID, StatusCode.INVALID_PARAMETER)
            nodes, inputs = len(raw[keys.KEY_LAYERS]), len(raw[keys.KEY_MEAN])
            if nodes > K.MAX_NODES or inputs > K.MAX_NODES:
                raise ValueError(f"{nodes} nodes and {inputs} inputs are outside the limits")
            weights = np.zeros((nodes, inputs + nodes), dtype=np.float64)
            for target, source, weight in raw[keys.KEY_LINKS]:
                if not 0 <= int(target) < nodes or not 0 <= int(source) < inputs + nodes:
                    raise ValueError("a link points outside the network")
                weights[int(target), int(source)] = float(weight)
            return ServiceResult.s_Ok(
                SpeechNetworkWeights(
                    raw[keys.KEY_MEAN],
                    raw[keys.KEY_STD],
                    raw[keys.KEY_LAYERS],
                    weights,
                    raw[keys.KEY_BIAS],
                    raw[keys.KEY_LEAK],
                    int(raw[keys.KEY_OUTPUTS]),
                ),
                K.MSG_MODEL_OK,
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{K.MSG_MODEL_INVALID}: {exc}", StatusCode.INVALID_PARAMETER
            )
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Return the JSON form; only existing links are listed."""
        try:
            links = [
                [int(target), int(source), float(self.m_weights[target, source])]
                for target, source in np.argwhere(self.m_weights != 0.0)
            ]
            return {
                self.KEY_MEAN: self.m_mean.tolist(),
                self.KEY_STD: self.m_std.tolist(),
                self.KEY_LAYERS: self.m_layers.tolist(),
                self.KEY_BIAS: self.m_bias.tolist(),
                self.KEY_LEAK: self.m_leak.tolist(),
                self.KEY_OUTPUTS: self.m_output_count,
                self.KEY_LINKS: links,
            }
        except Exception:
            return {}
        finally:
            pass
