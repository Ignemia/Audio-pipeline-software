"""Scores a whole NEAT generation at once on the GPU, with the app's evaluation order."""

import time
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gpu_governor import GpuGovernor
from tools.vad_training.population_evaluator.utils import (
    Population_Gates,
    Population_Genome_Weights,
    Population_Size,
    Population_Speech_Found,
    Population_Trained_Values,
    Population_Whispers_Dropped,
)
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import BAND_STRIDE, Rating_Band_Loss


class PopulationEvaluator:
    """Every genome as a row of padded tensors; each hop updates the layers one after another.

    Node order inside a row: the eleven outputs first, then the hidden nodes. Evaluation order
    comes from the layer numbers, exactly like EvolvedSpeechNetwork.
    """

    INVALID_LOSS: float = 1e9
    INVALID_MARGIN: float = 0.1
    REST_HOPS: int = 64  # the card rests this often within one run

    def __init__(
        self,
        mean: np.ndarray,
        std: np.ndarray,
        device: str = "",
        rating: TrainingRating | None = None,
    ) -> None:
        """Bind the feature standardisation and the rating; pick the GPU when there is one."""
        try:
            self.__m_rating: TrainingRating = rating if rating is not None else TrainingRating()
            self.__m_torch: Any = TorchModuleHost().m_require("torch")
            chosen = device or ("cuda" if self.__m_torch.cuda.is_available() else "cpu")
            self.__m_device: str = chosen
            self.__m_mean: np.ndarray = np.asarray(mean, dtype=np.float64)
            self.__m_std: np.ndarray = np.asarray(std, dtype=np.float64)
            self.__m_tensors: tuple[Any, Any, Any, Any] | None = None
            self.__m_gates: tuple[Any, ...] = ()  # empty while no network has any
            self.__m_valid: np.ndarray = np.zeros(0, dtype=bool)
            self.__m_depth: int = 1
            self.__m_size_cuts: np.ndarray = np.zeros(0)
            self.__m_governor: GpuGovernor = GpuGovernor()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PopulationEvaluator: {exc}") from exc
        finally:
            pass

    def m_get_device(self) -> str:
        """Return the device the population is scored on."""
        try:
            return self.__m_device
        except Exception:
            return "cpu"
        finally:
            pass

    def m_compile(self, genomes: list[Any]) -> bool:
        """Pack genomes into tensors; too large networks are marked invalid."""
        try:
            inputs, outputs = self.__m_mean.shape[0], N.OUTPUT_COUNT
            networks = []
            valid = np.ones(len(genomes), dtype=bool)
            for index, genome in enumerate(genomes):
                if (
                    len(genome.nodes) > K.MAX_NEURONS
                    or Population_Trained_Values(genome) > K.MAX_TRAINED_VALUES
                ):
                    valid[index] = False
                    networks.append(None)
                    continue
                networks.append(
                    Population_Genome_Weights(genome, self.__m_mean, self.__m_std, outputs)
                )
            size = max([outputs] + [net.m_layers.shape[0] for net in networks if net is not None])
            count = len(genomes)
            weight = np.zeros((count, size, inputs + size), dtype=np.float32)
            bias = np.zeros((count, size), dtype=np.float32)
            leak = np.zeros((count, size), dtype=np.float32)
            layer = np.full((count, size), -1, dtype=np.int64)
            depth = 1
            for index, net in enumerate(networks):
                if net is None:
                    continue
                nodes = net.m_layers.shape[0]
                hidden = nodes - outputs
                order = np.concatenate([np.arange(hidden, nodes), np.arange(hidden)])
                columns = np.concatenate([np.arange(inputs), inputs + order])
                weight[index, :nodes, : inputs + nodes] = net.m_weights[order][:, columns]
                bias[index, :nodes] = net.m_bias[order]
                leak[index, :nodes] = net.m_leak[order]
                layer[index, :nodes] = net.m_layers[order]
                depth = max(depth, int(net.m_layers[-1]) + 1)
            torch = self.__m_torch
            self.__m_tensors = tuple(
                torch.from_numpy(array).to(self.__m_device)
                for array in (weight, bias, leak, layer)
            )
            self.__m_gates = tuple(
                torch.from_numpy(array).to(self.__m_device)
                for array in Population_Gates(networks, inputs, size, outputs)
            )
            self.__m_valid = valid
            rule = self.__m_rating
            self.__m_size_cuts = np.array(
                [rule.m_size_cut(**Population_Size(genome)) for genome in genomes]
            )
            self.__m_depth = depth
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_walk(self, features: np.ndarray) -> Any:
        """Yield the (genomes, 11, scenes) outputs of every hop of a (scenes, hops, 16) batch."""
        try:
            torch = self.__m_torch
            if self.__m_tensors is None:
                raise RuntimeError("no population was compiled")
            weight, bias, leak, layer = self.__m_tensors
            scenes, hops, inputs = features.shape
            genomes, size = bias.shape
            standard = (features - self.__m_mean) / self.__m_std
            stream = torch.from_numpy(standard.astype(np.float32)).to(self.__m_device)
            values = torch.zeros((genomes, inputs + size, scenes), device=self.__m_device)
            masks = [(layer == depth).unsqueeze(2) for depth in range(self.__m_depth)]
            leak3, bias3 = leak.unsqueeze(2), bias.unsqueeze(2)
            began, card = time.perf_counter(), self.__m_device != "cpu"
            for hop in range(hops):
                values[:, :inputs, :] = stream[:, hop, :].T.unsqueeze(0)
                for mask in masks:
                    total, taken = torch.bmm(weight, values) + bias3, leak3
                    if self.__m_gates:
                        total, taken = self.__m_gate(values, total, taken)
                    target = torch.tanh(total)
                    state = values[:, inputs:, :]
                    values[:, inputs:, :] = torch.where(
                        mask, state + taken * (target - state), state
                    )
                yield values[:, inputs : inputs + N.OUTPUT_COUNT, :]
                if card and ((hop + 1) % self.REST_HOPS == 0 or hop + 1 == hops):
                    torch.cuda.synchronize()  # CUDA calls only queue the work
                    self.__m_governor.m_rest(time.perf_counter() - began)
                    began = time.perf_counter()
        except Exception:
            raise
        finally:
            pass

    def __m_gate(self, values: Any, total: Any, leak: Any) -> tuple[Any, Any]:
        """Return the neurons' sums and the share of the new value, both after the gates.

        Only neurons with gates are calculated; the others get a correction of 0.
        """
        try:
            torch = self.__m_torch
            links, rows, hold_bias, reset_bias, plain, has_hold, has_reset = self.__m_gates
            past, hold, reset = torch.bmm(links, values).chunk(3, dim=1)
            places = rows.expand(-1, -1, values.shape[2])
            shut = torch.sigmoid(-(reset + reset_bias)) * has_reset
            total = total.scatter_add(1, places, -shut * past)
            change = (torch.sigmoid(-(hold + hold_bias)) - plain) * has_hold
            return total, leak.expand_as(total).scatter_add(1, places, change)
        except Exception:
            raise
        finally:
            pass

    def m_outputs(self, features: np.ndarray) -> np.ndarray:
        """Return every output of every genome: (genomes, scenes, hops, 11)."""
        try:
            torch = self.__m_torch
            with torch.no_grad():
                hops = [step.permute(0, 2, 1).clone() for step in self.__m_walk(features)]
                return torch.stack(hops, dim=2).cpu().numpy()
        except Exception as exc:
            raise RuntimeError(f"population run failed: {exc}") from exc
        finally:
            pass

    def m_evaluate(
        self, features: np.ndarray, labels: np.ndarray, bands: np.ndarray, *,
        by_rating: bool = False,
    ) -> np.ndarray:
        """Return one loss per genome: the rating's speech, whisper and resonance parts.

        0 is perfect. The whisper part is the error of telling whispers from noise, both counted
        alike however rare whispers are.

        labels is (scenes, hops); bands is (scenes, 10) targets in (-1, 1). A NaN target is left
        out on its own, so one unlabelled formant does not silence the others. by_rating also
        adds the rating's own speech score and its count of dropped whispers, which the smooth
        training loss only follows roughly.
        """
        try:
            torch = self.__m_torch
            with torch.no_grad():
                truth = torch.from_numpy(labels).to(self.__m_device)
                targets = torch.from_numpy(np.nan_to_num(bands).astype(np.float32))
                targets = targets.to(self.__m_device).unsqueeze(0)
                known = torch.from_numpy(np.isfinite(bands[:, 0::2])).to(self.__m_device)
                shares = torch.tensor(self.__m_rating.m_formant_weights, device=self.__m_device)
                quiet = ~truth.any(dim=1)
                whispered = ~known.any(dim=1)  # speech without any resonance band
                genomes = self.__m_valid.shape[0]
                positive = torch.zeros(genomes, device=self.__m_device)
                negative = torch.zeros(genomes, device=self.__m_device)
                band_sum = torch.zeros(genomes, device=self.__m_device)
                band_count, dropped = 0.0, torch.zeros(genomes, device=self.__m_device)
                leaked = torch.zeros(genomes, device=self.__m_device)
                unsure = torch.zeros(genomes, device=self.__m_device)
                opened = torch.zeros((genomes, labels.shape[0]), device=self.__m_device)
                above = opened.clone()
                scores: list[Any] = []
                for hop, step in enumerate(self.__m_walk(features)):
                    if hop < K.BURN_IN_HOPS:
                        continue
                    logit = N.LOGIT_GAIN * step[:, 0, :]
                    speech = truth[:, hop]
                    if by_rating:
                        scores.append(step[:, 0, :].clone())
                    positive += (torch.nn.functional.softplus(-logit) * speech).sum(dim=1)
                    negative += (torch.nn.functional.softplus(logit) * ~speech).sum(dim=1)
                    whisper = speech & whispered
                    dropped += ((logit <= 0.0) & whisper).sum(dim=1)
                    unsure += (torch.nn.functional.softplus(-logit) * whisper).sum(dim=1)
                    leaked += ((logit > 0.0) & ~speech).sum(dim=1)
                    if hop % BAND_STRIDE == 0:
                        use = known & speech[:, None]
                        values = step[:, 1:, :].permute(0, 2, 1)
                        error = Rating_Band_Loss(torch, self.__m_rating, values, targets)
                        band_sum += (error * use).sum(dim=(1, 2))
                        band_count += float((use * shares).sum())
                    now = (logit > 0.0).float()
                    opened = torch.maximum(opened, now * above)
                    above = now
                used = truth[:, K.BURN_IN_HOPS :]
                speech_hops = max(1.0, float(used.sum()))
                other_hops = max(1.0, float((~used).sum()))
                loss = 0.5 * (positive / speech_hops + negative / other_hops)
                if bool(quiet.any()):
                    loss += self.__m_rating.m_opening_penalty * opened[:, quiet].mean(dim=1)
                loss += self.__m_rating.m_open_time_penalty * leaked / other_hops
                whispers = float((used & whispered[:, None]).sum())
                power = self.__m_rating.m_speech_power
                reward = self.__m_rating.m_whisper_power if whispers else 0.0
                whispers, total = max(1.0, whispers), power + reward + 1.0
                apart = 0.5 * (unsure / whispers + negative / other_hops)
                loss = power * loss + reward * apart + band_sum / max(1e-6, band_count)
                loss = loss / total
                loss += self.__m_rating.m_whisper_cut(dropped / whispers)
                if by_rating:
                    heard = torch.stack(scores, dim=2)
                    missed = Population_Whispers_Dropped(torch, heard, labels, bands)
                    loss += self.__m_rating.m_whisper_cut(missed)
                    found = Population_Speech_Found(torch, heard, labels).clamp(min=1e-3)
                    loss -= power / total * torch.log(found)
                result = loss.cpu().numpy().astype(np.float64) + self.__m_size_cuts
            if self.__m_valid.any():
                # Just worse than the worst: a huge value would flatten species selection.
                result[~self.__m_valid] = result[self.__m_valid].max() + self.INVALID_MARGIN
            else:
                result[:] = self.INVALID_LOSS
            return result
        except Exception as exc:
            raise RuntimeError(f"population scoring failed: {exc}") from exc
        finally:
            pass
