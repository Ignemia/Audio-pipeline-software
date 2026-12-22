"""Evolved networks whose values can be trained by gradient, several side by side."""

import copy
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.population_evaluator.utils import Population_Node_Layers


class EvolvedTorchNetwork:
    """Computes exactly what the app computes: layer after layer, older values as memory.

    The networks may differ in links and number of layers. They share one layout: layer p has as
    many places as the widest layer p among them, and the outputs come last. Unused places have no
    links, so they stay at zero.
    """

    WEIGHT_LIMIT: float = 8.0
    BIAS_LIMIT: float = 6.0
    TIME_CONSTANT_MAX: float = 60.0
    CLIP: float = 1.0
    MOMENTS: tuple[str, ...] = ("exp_avg", "exp_avg_sq")

    def __init__(self, torch: Any, genomes: list[Any], inputs: int, device: Any) -> None:
        """Lay out the networks and copy their values into trainable tensors."""
        try:
            self.__m_torch: Any = torch
            self.__m_genomes: list[Any] = list(genomes)
            self.__m_inputs: int = inputs
            self.__m_widths: list[int] = []
            self.__m_slots: list[dict[int, int]] = []
            self.__m_place()
            size = sum(self.__m_widths)
            shape = (len(genomes), size)
            weights = np.zeros((*shape, inputs + size), dtype=np.float32)
            mask = np.zeros(weights.shape, dtype=bool)
            bias, leak = np.zeros(shape, dtype=np.float32), np.ones(shape, dtype=np.float32)
            for index, genome in enumerate(genomes):
                for link, row, column in self.__m_links(index):
                    weights[index, row, column] = link.weight
                    mask[index, row, column] = True
                for key, slot in self.__m_slots[index].items():
                    bias[index, slot] = genome.nodes[key].bias
                    leak[index, slot] = 1.0 / max(1.0, genome.nodes[key].time_constant)
            self.__m_mask: Any = torch.from_numpy(mask).to(device)
            self.__m_values: list[Any] = [
                torch.tensor(value, device=device, requires_grad=True)
                for value in (weights, bias, leak)
            ]
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize EvolvedTorchNetwork: {exc}") from exc
        finally:
            pass

    def m_get_count(self) -> int:
        """Return how many networks are trained."""
        try:
            return len(self.__m_genomes)
        except Exception:
            return 0
        finally:
            pass

    def m_get_parameters(self) -> list[Any]:
        """Return the trainable tensors: weights, biases and leaks."""
        try:
            return list(self.__m_values)
        except Exception:
            return []
        finally:
            pass

    def m_forward(self, features: Any) -> Any:
        """Return (networks, scenes, hops, 11) values in (-1, 1) for (scenes, hops, inputs)."""
        try:
            torch = self.__m_torch
            weights, bias, leak = self.__m_values
            linked = (weights * self.__m_mask).transpose(1, 2)
            heard, own = linked[:, : self.__m_inputs], linked[:, self.__m_inputs :]
            own_parts = own.split(self.__m_widths, dim=2)
            leaks = leak[:, None].split(self.__m_widths, dim=2)
            states = [
                torch.zeros((len(self.__m_genomes), features.shape[0], width), device=bias.device)
                for width in self.__m_widths
            ]
            steps = []
            for hop in features.unbind(dim=1):
                drive = torch.matmul(hop, heard) + bias[:, None]
                for place, part in enumerate(drive.split(self.__m_widths, dim=2)):
                    old = states[place]
                    target = torch.tanh(
                        torch.baddbmm(part, torch.cat(states, dim=2), own_parts[place])
                    )
                    states[place] = old + leaks[place] * (target - old)
                steps.append(states[-1])
            return torch.stack(steps, dim=2)
        except Exception as exc:
            raise RuntimeError(f"network run failed: {exc}") from exc
        finally:
            pass

    def m_clip_gradients(self) -> bool:
        """Limit the step of every network on its own, so none slows the others."""
        try:
            torch = self.__m_torch
            with torch.no_grad():
                grads = [value.grad for value in self.__m_values]
                parts = [grad.flatten(1).pow(2).sum(dim=1) for grad in grads]
                total = torch.stack(parts).sum(dim=0).sqrt()
                scale = (self.CLIP / (total + 1e-6)).clamp(max=1.0)
                for grad in grads:
                    grad.mul_(scale.view(-1, *[1] * (grad.dim() - 1)))
            return True
        except Exception:
            raise
        finally:
            pass

    def m_keep_limits(self) -> bool:
        """Keep the values inside the limits evolution has."""
        try:
            weights, bias, leak = self.__m_values
            with self.__m_torch.no_grad():
                weights.clamp_(-self.WEIGHT_LIMIT, self.WEIGHT_LIMIT)
                bias.clamp_(-self.BIAS_LIMIT, self.BIAS_LIMIT)
                leak.clamp_(1.0 / self.TIME_CONSTANT_MAX, 1.0)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_keep(self, chosen: list[int], optimiser: Any) -> bool:
        """Go on with some of the networks; the optimiser keeps what it learned about them."""
        try:
            torch, before = self.__m_torch, self.__m_widths
            starts = np.cumsum([0, *before])
            hidden = max(
                Population_Node_Layers(self.__m_genomes[index], N.OUTPUT_COUNT)[0]
                for index in chosen
            )
            self.__m_genomes = [self.__m_genomes[index] for index in chosen]
            self.__m_place()
            places = [*range(hidden), len(before) - 1]
            slots = [
                int(starts[place]) + offset
                for place, width in zip(places, self.__m_widths, strict=True)
                for offset in range(width)
            ]
            device = self.__m_mask.device
            rows = torch.tensor(slots, device=device)
            columns = torch.cat([torch.arange(self.__m_inputs, device=device),
                                 rows + self.__m_inputs])
            kept = torch.tensor(chosen, device=device)

            def Part(value: Any) -> Any:
                """Cut the kept networks and places out of a tensor."""
                smaller = value.detach()[kept][:, rows]
                return smaller[:, :, columns] if value.dim() == 3 else smaller

            self.__m_mask = Part(self.__m_mask)
            fresh = []
            for value in self.__m_values:
                part, state = Part(value).requires_grad_(True), optimiser.state.pop(value, {})
                state.update({name: Part(state[name]) for name in self.MOMENTS if name in state})
                optimiser.state[part] = state
                fresh.append(part)
            self.__m_values = fresh
            optimiser.param_groups[0]["params"] = list(fresh)
            return True
        except Exception as exc:
            raise RuntimeError(f"networks cannot be dropped: {exc}") from exc
        finally:
            pass

    def m_genome(self, index: int) -> Any:
        """Return a copy of a network carrying the trained values."""
        try:
            tuned = copy.deepcopy(self.__m_genomes[index])
            weights, bias, leak = (
                value[index].detach().cpu().numpy().astype(np.float64)
                for value in self.__m_values
            )
            for link, row, column in self.__m_links(index, tuned):
                link.weight = float(weights[row, column])
            for key, slot in self.__m_slots[index].items():
                tuned.nodes[key].bias = float(bias[slot])
                tuned.nodes[key].time_constant = float(1.0 / leak[slot])
            return tuned
        except Exception as exc:
            raise ValueError(f"cannot store tuned values: {exc}") from exc
        finally:
            pass

    def __m_place(self) -> bool:
        """Give every neuron of every network its place in the shared layout."""
        try:
            columns = []
            for genome in self.__m_genomes:
                layers = Population_Node_Layers(genome, N.OUTPUT_COUNT)
                members: list[list[int]] = [[] for _ in range(layers[0])]
                for key in sorted(key for key in layers if key >= N.OUTPUT_COUNT):
                    members[layers[key]].append(key)
                columns.append(members)
            depth = max(len(members) for members in columns)
            self.__m_widths = [
                max(len(members[place]) for members in columns if place < len(members))
                for place in range(depth)
            ]
            starts = np.cumsum([0, *self.__m_widths])
            self.__m_widths.append(N.OUTPUT_COUNT)
            self.__m_slots = []
            for members in columns:
                slots = {key: int(starts[depth]) + key for key in range(N.OUTPUT_COUNT)}
                for place, keys in enumerate(members):
                    slots.update({key: int(starts[place]) + i for i, key in enumerate(keys)})
                self.__m_slots.append(slots)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_links(self, index: int, genome: Any = None) -> list[tuple[Any, int, int]]:
        """Return a network's enabled links with their row and column in the weights."""
        try:
            slots, found = self.__m_slots[index], []
            source_genome = genome if genome is not None else self.__m_genomes[index]
            for (source, target), link in source_genome.connections.items():
                if link.enabled and target in slots and (source < 0 or source in slots):
                    column = -source - 1 if source < 0 else self.__m_inputs + slots[source]
                    found.append((link, slots[target], column))
            return found
        except Exception:
            raise
        finally:
            pass
