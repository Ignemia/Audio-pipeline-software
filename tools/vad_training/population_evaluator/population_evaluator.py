"""Scores a whole NEAT generation at once on the GPU, with the app's evaluation order."""

import time
from typing import Any

import numpy as np

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gpu_governor import GpuGovernor
from tools.vad_training.population_evaluator.utils import (
    Population_Answer_Rows,
    Population_Gates,
    Population_Genome_Weights,
    Population_Job_Values,
    Population_Size,
    Population_Trained_Values,
)
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import (
    BAND_STRIDE,
    Rating_Band_Gain,
    Rating_Band_Loss,
    Rating_Error,
    Rating_Goal_Share,
    Rating_Groups,
    Rating_Marks,
    Rating_Sums,
)


class PopulationEvaluator:
    """Every genome as a row of padded tensors; each hop updates the layers one after another.

    Node order inside a row: the outputs first, then the hidden nodes. Evaluation order
    comes from the layer numbers, exactly like EvolvedSpeechNetwork.
    """

    INVALID_LOSS: float = 1e9
    INVALID_MARGIN: float = 0.1
    REST_HOPS: int = 64  # the card rests this often within one run
    GUIDE: float = 0.01  # of the smooth error: tells networks with equal points apart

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
            self.__m_device: str = TorchModuleHost.s_Device(self.__m_torch, device)
            self.__m_mean: np.ndarray = np.asarray(mean, dtype=np.float64)
            self.__m_std: np.ndarray = np.asarray(std, dtype=np.float64)
            self.__m_tensors: tuple[Any, Any, Any, Any] | None = None
            self.__m_gates: tuple[Any, ...] = ()  # empty while no network has any
            self.__m_valid: np.ndarray = np.zeros(0, dtype=bool)
            self.__m_depth: int = 1
            self.__m_size_cuts: np.ndarray = np.zeros(0)
            self.m_sized: bool = True  # whether the size is a part of the error
            self.m_jobs: float = 0.0  # what the trait neurons' jobs count, 1: as the points
            self.__m_answers: Any = None  # (genomes, 3) rows of the trait neurons
            self.__m_governor: GpuGovernor = GpuGovernor()
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize PopulationEvaluator: {exc}") from exc
        finally:
            pass

    def m_get_device(self) -> str:
        """Return the device the population is scored on."""
        try:
            return self.__m_device
        except Exception as exc:
            return AppLog.s_Handled(exc, "cpu")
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
            if self.__m_device.startswith("cuda"):  # other runs need what this one holds idle
                torch.cuda.empty_cache()
            self.__m_tensors = tuple(
                torch.from_numpy(array).to(self.__m_device)
                for array in (weight, bias, leak, layer)
            )
            self.__m_gates = tuple(
                torch.from_numpy(array).to(self.__m_device)
                for array in Population_Gates(networks, inputs, size, outputs)
            )
            self.__m_valid = valid
            found = Population_Answer_Rows(genomes, valid, outputs)
            self.__m_answers = None if found is None else torch.from_numpy(found).to(
                self.__m_device)
            rule = self.__m_rating
            self.__m_size_cuts = np.array(
                [rule.m_size_cut(**Population_Size(genome)) for genome in genomes]
            )
            self.__m_depth = depth
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_walk(self, features: np.ndarray) -> Any:
        """Yield (genomes, outputs, scenes) values for every hop of a (scenes, hops, 16) batch."""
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
                yield values[:, inputs:, :]  # outputs first, then the hidden neurons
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
        """Return every output of every genome: (genomes, scenes, hops, outputs)."""
        try:
            torch = self.__m_torch
            with torch.no_grad():
                hops = [step[:, : N.OUTPUT_COUNT].permute(0, 2, 1).clone()
                        for step in self.__m_walk(features)]
                return torch.stack(hops, dim=2).cpu().numpy()
        except Exception as exc:
            raise RuntimeError(f"population run failed: {exc}") from exc
        finally:
            pass

    def __m_on(self, step: Any) -> Any:
        """Return which trait neurons are on: (genomes, 3, scenes) ones and zeros."""
        try:
            rows = self.__m_answers.unsqueeze(2).expand(-1, -1, step.shape[2])
            return (step.gather(1, rows) > 0.0).float()
        except Exception:
            raise
        finally:
            pass

    def m_job_facts(self, features: np.ndarray, labels: np.ndarray) -> dict[str, float]:
        """Return how well the trait neurons of the first compiled network do their jobs;
        empty when it has none.
        """
        try:
            if self.__m_answers is None:
                return {}
            torch = self.__m_torch
            with torch.no_grad():
                kinds = torch.from_numpy(labels.astype(np.int8)).to(self.__m_device)
                groups = Rating_Groups(torch, kinds)
                shape = (self.__m_valid.shape[0], 3, len(groups))
                jobs = torch.zeros(shape, device=self.__m_device)
                for hop, step in enumerate(self.__m_walk(features)):
                    if hop >= K.BURN_IN_HOPS:
                        jobs += self.__m_on(step) @ groups[:, :, hop].T
                done = Population_Job_Values(jobs, groups[:, :, K.BURN_IN_HOPS :])
                return AnswerNeurons.s_Facts(done[0])
        except Exception as exc:
            raise RuntimeError(f"the jobs cannot be measured: {exc}") from exc
        finally:
            pass

    def m_evaluate(
        self, features: np.ndarray, labels: np.ndarray, bands: np.ndarray
    ) -> np.ndarray:
        """Return one error per genome by the rating's importances; 0 is perfect.

        labels is (scenes, hops) with a VoiceKind each; every kind counts the same however rare
        it is. bands is (scenes, 10) targets in (-1, 1). A NaN target is left out on its own, so
        one unlabelled formant does not silence the others. Good bands lower the error a little,
        bad ones cost nothing. With goals the error is what is missing to the most points.
        """
        try:
            torch, rule, card = self.__m_torch, self.__m_rating, self.__m_device
            with torch.no_grad():
                kinds = torch.from_numpy(labels.astype(np.int8)).to(card)
                marks = Rating_Marks(torch, kinds, rule)
                targets = torch.from_numpy(np.nan_to_num(bands).astype(np.float32))
                targets = targets.to(card).unsqueeze(0)
                known = torch.from_numpy(np.isfinite(bands[:, 0::2])).to(card)
                shares = torch.tensor(rule.m_formant_weights, device=card)
                quiet, genomes = ~(kinds > 0).any(dim=1), self.__m_valid.shape[0]
                sums: tuple[Any, ...] = ()
                leaked, band_sum = (torch.zeros(genomes, device=card) for _ in range(2))
                dropped, band_count = torch.zeros((genomes, N.KIND_COUNT), device=card), 0.0
                opened = torch.zeros((genomes, labels.shape[0]), device=card)
                above, groups = opened.clone(), Rating_Groups(torch, kinds)
                passed = torch.zeros((genomes, len(groups)), device=card)
                jobs = torch.zeros((genomes, 3, len(groups)), device=card)
                asked = self.m_jobs > 0.0 and self.__m_answers is not None
                for hop, step in enumerate(self.__m_walk(features)):
                    if hop < K.BURN_IN_HOPS:
                        continue
                    here = marks[:, :, hop]
                    logit = N.LOGIT_GAIN * step[:, : N.BAND_FIRST, :]
                    fresh = Rating_Sums(torch, logit, here)
                    sums = fresh if not sums else tuple(
                        old + new for old, new in zip(sums, fresh, strict=True)
                    )
                    now = (logit[:, N.OPEN] > 0.0).float()
                    dropped += (1.0 - now) @ here[1:].T
                    leaked += now @ here[0]
                    passed += now @ groups[:, :, hop].T
                    if asked:
                        jobs += self.__m_on(step) @ groups[:, :, hop].T
                    if hop % BAND_STRIDE == 0:
                        use = known * here[int(VoiceKind.SPEECH)][:, None]
                        values = step[:, N.BAND_FIRST : N.OUTPUT_COUNT, :].permute(0, 2, 1)
                        error = Rating_Band_Loss(torch, rule, values, targets)
                        band_sum += (error * use).sum(dim=(1, 2))
                        band_count += float((use * shares).sum())
                    opened = torch.maximum(opened, now * above)
                    above = now
                held = marks[:, :, K.BURN_IN_HOPS :].sum(dim=(1, 2))
                penalty = rule.m_open_time_penalty * leaked / held[0].clamp(min=1.0)
                if bool(quiet.any()):
                    penalty += rule.m_opening_penalty * opened[:, quiet].mean(dim=1)
                loss = Rating_Error(torch, rule, sums, held, penalty)
                missed = dropped / held[1:].clamp(min=1.0)
                loss += rule.m_whisper_cut(missed[:, int(VoiceKind.WHISPER) - 1])
                loss += rule.m_singing_cut(missed[:, int(VoiceKind.SINGING) - 1])
                mean = band_sum / max(1e-6, band_count)
                loss -= Rating_Band_Gain(torch, rule, mean, band_count)
                result = loss.cpu().numpy().astype(np.float64)
                if rule.m_has_goals():
                    points = Rating_Goal_Share(rule, passed, groups[:, :, K.BURN_IN_HOPS :])
                    if asked:  # the trait neurons' jobs bring points on top, in breeding
                        done = Population_Job_Values(jobs, groups[:, :, K.BURN_IN_HOPS :])
                        extra = np.maximum(0.0, 2.0 * done - 1.0).mean(axis=1)
                        points = (points + self.m_jobs * extra) / (1.0 + self.m_jobs)
                    result = 1.0 - points + self.GUIDE * result
                result += self.__m_size_cuts * self.m_sized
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
