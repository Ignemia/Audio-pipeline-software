"""Checked contents of one network in the model file."""

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.formant_vad.formant_vad_constants import FormantVadConstants as K


class SpeechNetworkWeights:
    """Arrays of one evolved network, validated before anything runs on them.

    Nodes are sorted by layer and the outputs are the last nodes, all in the last layer. Column c
    of the weight matrix is feature c for c < inputs, else node c - inputs; 0 means no link.

    The hold and reset matrices have the same layout. They belong to a node's two gates; a node
    without such weights has no gate. Files without gates carry schema version 1.
    """

    KEY_MEAN: str = "mean"
    KEY_STD: str = "std"
    KEY_LAYERS: str = "layers"
    KEY_BIAS: str = "bias"
    KEY_LEAK: str = "leak"
    KEY_OUTPUTS: str = "outputs"
    KEY_LINKS: str = "links"  # [target node, source column, weight]
    KEY_HOLD: str = "hold_links"
    KEY_RESET: str = "reset_links"
    KEY_RESET_BIAS: str = "reset_bias"
    KEY_LOOKBACK: str = "lookback_ms"  # times of the inputs behind the 16 bands

    def __init__(
        self,
        mean: np.ndarray,
        std: np.ndarray,
        layers: np.ndarray,
        weights: np.ndarray,
        bias: np.ndarray,
        leak: np.ndarray,
        output_count: int,
        gates: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None,
        lookback_ms: tuple[float, ...] = (),
    ) -> None:
        """Store the arrays; raises ValueError when they do not form a valid network.

        gates holds the hold weights, the reset weights and the reset biases. lookback_ms are the
        times of the inputs that LookbackInputs adds to the 16 bands.
        """
        try:
            self.m_mean: np.ndarray = np.asarray(mean, dtype=np.float64)
            self.m_std: np.ndarray = np.asarray(std, dtype=np.float64)
            self.m_layers: np.ndarray = np.asarray(layers, dtype=np.intp)
            self.m_weights: np.ndarray = np.asarray(weights, dtype=np.float64)
            self.m_bias: np.ndarray = np.asarray(bias, dtype=np.float64)
            self.m_leak: np.ndarray = np.asarray(leak, dtype=np.float64)
            self.m_output_count: int = output_count
            self.m_lookback_ms: tuple[float, ...] = tuple(float(time) for time in lookback_ms)
            blank = np.zeros_like(self.m_weights)
            hold, reset, open_bias = gates or (blank, blank, np.zeros_like(self.m_bias))
            self.m_hold: np.ndarray = np.asarray(hold, dtype=np.float64)
            self.m_reset: np.ndarray = np.asarray(reset, dtype=np.float64)
            self.m_reset_bias: np.ndarray = np.asarray(open_bias, dtype=np.float64)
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
            if self.m_lookback_ms and inputs != K.INPUT_COUNT * (1 + 2 * len(self.m_lookback_ms)):
                return f"{inputs} inputs do not fit the lookback times"
            if any(not 0.0 < time <= K.LOOKBACK_MOST_MS for time in self.m_lookback_ms):
                return "a lookback time is outside the limits"
            if self.m_std.shape != (inputs,) or self.m_weights.shape != (nodes, inputs + nodes):
                return "feature or weight arrays have the wrong shape"
            if not self.m_hold.shape == self.m_weights.shape == self.m_reset.shape:
                return "gate arrays have the wrong shape"
            per_node = (self.m_bias, self.m_leak, self.m_reset_bias)
            if any(array.shape != (nodes,) for array in per_node):
                return "bias or leak arrays have the wrong shape"
            for array in (self.m_mean, self.m_std, self.m_weights, *per_node, self.m_hold,
                          self.m_reset):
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
            matrices = [
                keys.s_Matrix(raw.get(key, []), nodes, inputs + nodes)
                for key in (keys.KEY_HOLD, keys.KEY_RESET)
            ]
            return ServiceResult.s_Ok(
                SpeechNetworkWeights(
                    raw[keys.KEY_MEAN],
                    raw[keys.KEY_STD],
                    raw[keys.KEY_LAYERS],
                    keys.s_Matrix(raw[keys.KEY_LINKS], nodes, inputs + nodes),
                    raw[keys.KEY_BIAS],
                    raw[keys.KEY_LEAK],
                    int(raw[keys.KEY_OUTPUTS]),
                    (matrices[0], matrices[1], raw.get(keys.KEY_RESET_BIAS, np.zeros(nodes))),
                    tuple(raw.get(keys.KEY_LOOKBACK, ())),
                ),
                K.MSG_MODEL_OK,
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{K.MSG_MODEL_INVALID}: {exc}", StatusCode.INVALID_PARAMETER
            )
        finally:
            pass

    @staticmethod
    def s_Matrix(links: list[list[float]], nodes: int, columns: int) -> np.ndarray:
        """Return the weights of [target, source, weight] entries as a matrix."""
        try:
            weights = np.zeros((nodes, columns), dtype=np.float64)
            for target, source, weight in links:
                if not 0 <= int(target) < nodes or not 0 <= int(source) < columns:
                    raise ValueError("a link points outside the network")
                weights[int(target), int(source)] = float(weight)
            return weights
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Links(weights: np.ndarray) -> list[list[float]]:
        """Return the entries of a matrix that are not 0, as the JSON form lists them."""
        try:
            return [
                [int(target), int(source), float(weights[target, source])]
                for target, source in np.argwhere(weights != 0.0)
            ]
        except Exception:
            raise
        finally:
            pass

    def m_is_gated(self) -> bool:
        """Return True when any node has a gate."""
        try:
            return bool(self.m_hold.any() or self.m_reset.any())
        except Exception:
            return False
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Return the JSON form; only existing links are listed, and gates only if there are any."""
        try:
            gates: dict[str, object] = {
                self.KEY_HOLD: self.s_Links(self.m_hold),
                self.KEY_RESET: self.s_Links(self.m_reset),
                self.KEY_RESET_BIAS: self.m_reset_bias.tolist(),
            }
            return {
                self.KEY_MEAN: self.m_mean.tolist(),
                self.KEY_STD: self.m_std.tolist(),
                self.KEY_LAYERS: self.m_layers.tolist(),
                self.KEY_BIAS: self.m_bias.tolist(),
                self.KEY_LEAK: self.m_leak.tolist(),
                self.KEY_OUTPUTS: self.m_output_count,
                self.KEY_LINKS: self.s_Links(self.m_weights),
                **(gates if self.m_is_gated() else {}),
                **({self.KEY_LOOKBACK: list(self.m_lookback_ms)} if self.m_lookback_ms else {}),
            }
        except Exception:
            return {}
        finally:
            pass
