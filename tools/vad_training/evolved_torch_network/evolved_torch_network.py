"""Evolved networks whose values can be trained by gradient, several side by side."""

import pickle
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.answer_wiring import AnswerWiring
from tools.vad_training.evolved_torch_network.utils import Trait_Places
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.population_evaluator.utils import Population_Node_Layers, Population_Size


class EvolvedTorchNetwork:
    """Computes exactly what the app computes: layer after layer, older values as memory.

    The networks may differ in links and number of layers. They share one layout: layer p has as
    many places as the widest layer p among them, and the outputs come last. Unused places have no
    links, so they stay at zero.

    The weights have one row per value to calculate: for each layer its neurons, then the hold
    gates and the reset gates. Neurons with gates come first in a layer, so there are only as many
    gate rows as needed, and none for networks without gates.
    """

    WEIGHT_LIMIT: float = 8.0
    BIAS_LIMIT: float = 6.0
    TIME_CONSTANT_MAX: float = 60.0
    CLIP: float = 1.0
    BYTES_PER_VALUE: int = 22  # card memory of a training step per network, scene, hop and row

    def __init__(self, torch: Any, genomes: list[Any], inputs: int, device: Any) -> None:
        """Lay out the networks and copy their values into trainable tensors."""
        try:
            self.__m_torch: Any = torch
            self.__m_genomes: list[Any] = list(genomes)
            self.__m_inputs: int = inputs
            self.__m_widths: list[int] = []
            self.__m_slots: list[dict[int, int]] = []
            self.__m_gates: list[int] = []  # gated neurons in each layer
            self.__m_segments: int = 1
            self.__m_watched: list[Any] | None = None  # all neurons of every hop (m_effects)
            self.__m_fixed: list[tuple[Any, Any, Any]] = []  # tensor, where, value (m_freeze)
            self.__m_place()
            size, places = sum(self.__m_widths), len(self.__m_widths)
            self.__m_rows: list[int] = [
                self.__m_widths[place] + 2 * self.__m_gates[place] for place in range(places)
            ]
            shape = (len(genomes), sum(self.__m_rows))
            weights = np.zeros((*shape, inputs + size), dtype=np.float32)
            mask = np.zeros(weights.shape, dtype=bool)
            bias = np.zeros(shape, dtype=np.float32)
            leak = np.ones((len(genomes), size), dtype=np.float32)
            low, high = np.full(shape, -self.BIAS_LIMIT), np.full(shape, self.BIAS_LIMIT)
            has = np.zeros((2, len(genomes), size), dtype=bool)
            for index, genome in enumerate(genomes):
                for link, name, row, column in self.__m_links(index):
                    weights[index, row, column] = getattr(link, name)
                    mask[index, row, column] = True
                gated = GeneGates.s_Neurons(genome)
                for key, slot in self.__m_slots[index].items():
                    row, share = self.__m_row(slot), 1.0 / max(1.0, genome.nodes[key].time_constant)
                    bias[index, row], leak[index, slot] = genome.nodes[key].bias, share
                    if key in gated[0]:
                        hold = self.__m_row(slot, GeneGates.HOLD)
                        bias[index, hold] = self.s_HoldBias(share)
                        low[index, hold] = self.s_HoldBias(1.0)
                        high[index, hold] = self.s_HoldBias(1.0 / self.TIME_CONSTANT_MAX)
                        has[0, index, slot] = True
                    if key in gated[1]:
                        bias[index, self.__m_row(slot, GeneGates.RESET)] = GeneGates.s_Bias(
                            genome.nodes[key]
                        )
                        has[1, index, slot] = True
            self.__m_mask: Any = torch.from_numpy(mask).to(device)
            self.__m_has: Any = torch.from_numpy(has).to(device)
            self.__m_limits: tuple[Any, Any] = (
                torch.from_numpy(low.astype(np.float32)).to(device),
                torch.from_numpy(high.astype(np.float32)).to(device),
            )
            source = np.repeat(np.arange(places), self.__m_widths)
            target = np.repeat(np.arange(places), self.__m_rows)
            back = (source[:, None] >= target[None, :]).astype(np.float32)
            self.__m_back: Any = torch.from_numpy(back).to(device)
            self.m_traits: Any = None  # trait neurons in the last run, (.., .., .., 3)
            self.__m_has_traits, self.__m_trait_rows, self.__m_signs = Trait_Places(
                torch, self.__m_genomes, self.__m_slots, self.__m_inputs,
                self.__m_row, device)
            self.__m_values: list[Any] = [
                torch.tensor(value, device=device, requires_grad=True)
                for value in (weights, bias, leak)
            ]
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize EvolvedTorchNetwork: {exc}") from exc
        finally:
            pass

    def m_job_loss(self, kinds: Any, weight: float) -> Any:
        """Return what the trait neurons miss of their jobs in the last run, per network,
        times weight; kinds are the labels of the scenes of that run.
        """
        try:
            if self.m_traits is None or weight <= 0.0:
                return 0.0
            burn = K.BURN_IN_HOPS
            missed = AnswerNeurons.s_Loss(
                self.__m_torch, self.m_traits[:, :, burn:], kinds[:, burn:])
            return weight * missed * self.__m_has_traits
        except Exception:
            raise
        finally:
            pass

    def m_job_facts(self, kinds: Any, index: int) -> dict[str, float]:
        """Return the job facts of one network in the last run; empty without trait neurons."""
        try:
            if self.m_traits is None or not float(self.__m_has_traits[index]):
                return {}
            burn = K.BURN_IN_HOPS
            return AnswerNeurons.s_Measured(
                self.__m_torch, self.m_traits[index : index + 1, :, burn:], kinds[:, burn:])[0]
        except Exception:
            raise
        finally:
            pass

    def m_get_memory(self, scenes: int, hops: int) -> int:
        """Return about how many bytes of the card one training step of all networks takes."""
        try:
            return self.BYTES_PER_VALUE * len(self.__m_genomes) * scenes * hops * sum(self.__m_rows)
        except Exception:
            raise
        finally:
            pass

    def m_set_segments(self, count: int) -> bool:
        """Set into how many parts a training step cuts the hops; 1 keeps every value."""
        try:
            self.__m_segments = max(1, count)
            return True
        except TypeError as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_get_count(self) -> int:
        """Return how many networks are trained."""
        try:
            return len(self.__m_genomes)
        except Exception as exc:
            return AppLog.s_Handled(exc, 0)
        finally:
            pass

    def m_get_sizes(self) -> list[dict[str, Any]]:
        """Return the neurons and connections of every network."""
        try:
            return [Population_Size(genome) for genome in self.__m_genomes]
        except Exception:
            raise
        finally:
            pass

    def m_get_parameters(self) -> list[Any]:
        """Return the trainable tensors: weights, biases and leaks."""
        try:
            return list(self.__m_values)
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass

    def m_forward(self, features: Any) -> Any:
        """Return (networks, scenes, hops, outputs) values in (-1, 1) for (scenes, hops, inputs).

        With more than one segment (m_set_segments) a training step keeps only the values at the
        segment borders and calculates each segment once more on the way back.
        """
        try:
            torch = self.__m_torch
            weights, bias, leak = self.__m_values
            linked = (weights * self.__m_mask).transpose(1, 2)
            heard, own = linked[:, : self.__m_inputs], linked[:, self.__m_inputs :]
            widths = self.__m_widths
            starts = [sum(widths[:place]) for place in range(len(widths) + 1)]
            ends = [sum(self.__m_rows[: place + 1]) for place in range(len(widths))]
            onward = [  # links into later layers carry this hop's values ...
                own[:, starts[place] : starts[place + 1], ends[place] :]
                for place in range(len(widths) - 1)
            ]
            memory = own * self.__m_back  # ... all others those of the hop before
            leaks = leak[:, None].split(widths, dim=2)
            state = torch.zeros((*features.shape[:1], leak.shape[1]), device=bias.device)
            state = state.expand(len(self.__m_genomes), -1, -1)
            picked = self.__m_trait_rows

            def Run(part: Any, before: Any) -> tuple[Any, Any]:
                """Return the outputs of these hops and the neurons after them."""
                try:
                    now, steps = before, []
                    for hop in part.unbind(dim=1):
                        heard_now = torch.matmul(hop, heard) + bias[:, None]
                        if any(self.__m_gates):
                            now, last = self.__m_gated_hop(heard_now, now, memory, onward, leaks)
                        else:
                            now, last = self.__m_plain_hop(heard_now, now, memory, onward, leaks)
                        steps.append(last if picked is None else torch.cat([
                            last, now.gather(2, picked[:, None].expand(
                                -1, now.shape[1], -1))], dim=2))
                        if self.__m_watched is not None:
                            self.__m_watched.append(now.detach())
                    return torch.stack(steps, dim=2), now
                except Exception:
                    raise
                finally:
                    pass

            if self.__m_segments < 2 or not torch.is_grad_enabled():
                found = Run(features, state)[0]
            else:
                outputs = []
                for part in features.chunk(self.__m_segments, dim=1):
                    made, state = torch.utils.checkpoint.checkpoint(
                        Run, part, state, use_reentrant=False
                    )
                    outputs.append(made)
                found = torch.cat(outputs, dim=2)
            self.m_traits = None if picked is None else found[..., N.OUTPUT_COUNT :]
            return found[..., : N.OUTPUT_COUNT]
        except Exception as exc:
            raise RuntimeError(f"network run failed: {exc}") from exc
        finally:
            pass

    def m_effects(
        self, features: Any, outputs: int, first: int
    ) -> tuple[dict[int, float], dict[tuple[tuple[int, int], str], float], dict[int, float]]:
        """Return the average of every source, and how far the outputs move without each part.

        For copies of one network. The parts are its links (ends and name of the strength) and its
        neurons. An effect is the squared change of the first outputs, from hop first on, when the
        part gives only its average; each copy estimates it with other random signs.
        """
        try:
            torch, (weights, bias, _) = self.__m_torch, self.__m_values
            self.__m_watched = []
            answers = self.m_forward(features)[:, :, first:, :outputs]
            signs = 2.0 * torch.randint(0, 2, answers.shape, device=answers.device) - 1.0
            slopes = torch.autograd.grad((answers * signs).sum(), (weights, bias))
            neurons = torch.stack([hop[0].mean(dim=0) for hop in self.__m_watched[first:]])
            average = torch.cat((features[:, first:].mean(dim=(0, 1)), neurons.mean(dim=0)))
            moved = weights.detach() * self.__m_mask * (slopes[0] - average * slopes[1][..., None])
            links = moved.square().mean(dim=0).cpu().numpy()
            whole = moved.sum(dim=1).square().mean(dim=0).cpu().numpy()
            columns = {-place - 1: place for place in range(self.__m_inputs)}
            slots = {key: self.__m_inputs + slot for key, slot in self.__m_slots[0].items()}
            names = {column: key for key, column in {**columns, **slots}.items()}
            parts = {}
            for (source, target), link in self.__m_genomes[0].connections.items():
                for name in (GeneGates.VALUE, *GeneGates.KINDS):
                    if link.enabled and getattr(link, name, 0.0):
                        row = self.__m_row(self.__m_slots[0][target], name)
                        column = columns.get(source, slots.get(source, 0))
                        parts[(source, target), name] = float(links[row, column])
            means = average.cpu().numpy()
            return ({key: float(means[column]) for column, key in names.items()}, parts,
                    {key: float(whole[column]) for key, column in slots.items()})
        except Exception as exc:
            raise RuntimeError(f"effects cannot be measured: {exc}") from exc
        finally:
            self.__m_watched = None

    def __m_plain_hop(
        self, heard: Any, state: Any, memory: Any, onward: list[Any], leaks: tuple[Any, ...]
    ) -> tuple[Any, Any]:
        """Advance networks without gates one hop; returns all neurons and the outputs."""
        try:
            torch, fresh = self.__m_torch, []
            rest = torch.baddbmm(heard, state, memory)
            for place, old in enumerate(state.split(self.__m_widths, dim=2)):
                part, rest = rest.split(
                    (self.__m_widths[place], rest.shape[2] - self.__m_widths[place]), dim=2
                )
                fresh.append(torch.lerp(old, torch.tanh(part), leaks[place]))
                if place < len(onward):
                    rest = torch.baddbmm(rest, fresh[-1], onward[place])
            return torch.cat(fresh, dim=2), fresh[-1]
        except Exception:
            raise
        finally:
            pass

    def __m_gated_hop(
        self, rest: Any, state: Any, memory: Any, onward: list[Any], leaks: tuple[Any, ...]
    ) -> tuple[Any, Any]:
        """Advance networks with gates one hop; returns all neurons and the outputs.

        rest starts as bias and bands; what the past adds stays apart, for the reset gates.
        """
        try:
            torch, fresh, first = self.__m_torch, [], 0
            past = torch.bmm(state, memory)
            for place, old in enumerate(state.split(self.__m_widths, dim=2)):
                rows, width, gates = self.__m_rows[place], self.__m_widths[place], (
                    self.__m_gates[place]
                )
                part, rest = rest.split((rows, rest.shape[2] - rows), dim=2)
                then, past = past.split((rows, past.shape[2] - rows), dim=2)
                heard, taken = then[:, :, :width], leaks[place]
                if gates:
                    has_hold, has_reset = self.__m_has[:, :, None, first : first + gates]
                    hold, reset = (part + then)[:, :, width:].split(gates, dim=2)
                    opened = torch.where(has_reset, torch.sigmoid(reset), 1.0)
                    taken = torch.cat((
                        torch.where(has_hold, torch.sigmoid(-hold), taken[:, :, :gates]),
                        taken[:, :, gates:].expand(-1, hold.shape[1], -1),
                    ), dim=2)
                    heard = torch.cat((heard[:, :, :gates] * opened, heard[:, :, gates:]), dim=2)
                fresh.append(torch.lerp(old, torch.tanh(part[:, :, :width] + heard), taken))
                if place < len(onward):
                    rest = torch.baddbmm(rest, fresh[-1], onward[place])
                first += width
            return torch.cat(fresh, dim=2), fresh[-1]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_HoldBias(leak: float) -> float:
        """Return the hold gate's bias for the share of the new value it takes by itself."""
        try:
            share = min(leak, N.GATED_LEAK_MAX)
            return float(np.log((1.0 - share) / share))
        except Exception:
            raise
        finally:
            pass

    def __m_row(self, slot: int, name: str = GeneGates.VALUE) -> int:
        """Return the row of the weights that calculates a neuron's value or one of its gates."""
        try:
            place = 0
            while slot >= self.__m_widths[place]:
                slot -= self.__m_widths[place]
                place += 1
            shift = {GeneGates.VALUE: 0, GeneGates.HOLD: self.__m_widths[place]}
            shift[GeneGates.RESET] = self.__m_widths[place] + self.__m_gates[place]
            return sum(self.__m_rows[:place]) + shift[name] + slot
        except Exception:
            raise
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
                bias.clamp_(*self.__m_limits)
                leak.clamp_(1.0 / self.TIME_CONSTANT_MAX, 1.0)
                for where, sign in self.__m_signs:  # trait neurons keep what they do
                    weights[where] = sign * (sign * weights[where]).clamp(
                        min=AnswerWiring.LEAST)
                for value, places, kept in self.__m_fixed:
                    value[places] = kept
            return True
        except Exception:
            raise
        finally:
            pass

    def m_freeze(self, targets: set[int]) -> bool:
        """Leave these neurons and everything that leads into them as they are now.

        m_keep_limits puts the values back after every training step.
        """
        try:
            weights, bias, leak = self.__m_values
            rows = self.__m_torch.zeros(bias.shape, dtype=self.__m_torch.bool)
            slots = self.__m_torch.zeros(leak.shape, dtype=self.__m_torch.bool)
            for index, places in enumerate(self.__m_slots):
                for key in targets & set(places):
                    rows[index, self.__m_row(places[key])] = True
                    slots[index, places[key]] = True
            self.__m_fixed = []
            for value, places in ((weights, rows), (bias, rows), (leak, slots)):
                where = places.to(value.device)
                self.__m_fixed.append((value, where, value.detach()[where].clone()))
            return True
        except Exception as exc:
            raise ValueError(f"neurons cannot be kept: {exc}") from exc
        finally:
            pass

    def m_genome(self, index: int) -> Any:
        """Return a copy of a network carrying the trained values."""
        try:
            tuned = pickle.loads(pickle.dumps(self.__m_genomes[index]))
            weights, bias, leak = (
                value[index].detach().cpu().numpy().astype(np.float64)
                for value in self.__m_values
            )
            for link, name, row, column in self.__m_links(index, tuned):
                setattr(link, name, float(weights[row, column]))
            gated = GeneGates.s_Neurons(self.__m_genomes[index])
            for key, slot in self.__m_slots[index].items():
                node = tuned.nodes[key]
                node.bias, node.time_constant = float(bias[self.__m_row(slot)]), 1.0 / leak[slot]
                if key in gated[0]:
                    hold = float(bias[self.__m_row(slot, GeneGates.HOLD)])
                    node.time_constant = 1.0 + np.exp(hold)
                if key in gated[1]:
                    node.reset_bias = float(bias[self.__m_row(slot, GeneGates.RESET)])
                node.time_constant = float(node.time_constant)
            return tuned
        except Exception as exc:
            raise ValueError(f"cannot store tuned values: {exc}") from exc
        finally:
            pass

    def __m_place(self) -> bool:
        """Give every neuron of every network its place in the shared layout."""
        try:
            columns, gates = [], []
            for genome in self.__m_genomes:
                layers = Population_Node_Layers(genome, N.OUTPUT_COUNT)
                members: list[list[int]] = [[] for _ in range(layers[0])]
                gated = set.union(*GeneGates.s_Neurons(genome))
                for key in sorted(layers, key=lambda key: (key not in gated, key)):
                    if key >= N.OUTPUT_COUNT:
                        members[layers[key]].append(key)
                columns.append(members)
                gates.append([len(gated & set(keys)) for keys in members])
                gates[-1].append(max((k + 1 for k in gated if k < N.OUTPUT_COUNT), default=0))
            depth = max(len(members) for members in columns)
            self.__m_widths = [
                max(len(members[place]) for members in columns if place < len(members))
                for place in range(depth)
            ]
            starts = np.cumsum([0, *self.__m_widths])
            self.__m_widths.append(N.OUTPUT_COUNT)
            self.__m_gates = [
                max(own[place] for own in gates if place < len(own) - 1) for place in range(depth)
            ]
            self.__m_gates.append(max(own[-1] for own in gates))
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

    def __m_links(self, index: int, genome: Any = None) -> list[tuple[Any, str, int, int]]:
        """Return the strengths of a network's enabled links: link, name, row and column."""
        try:
            slots, found = self.__m_slots[index], []
            source_genome = genome if genome is not None else self.__m_genomes[index]
            for (source, target), link in source_genome.connections.items():
                if link.enabled and target in slots and (source < 0 or source in slots):
                    column = -source - 1 if source < 0 else self.__m_inputs + slots[source]
                    names = [name for name in GeneGates.KINDS if getattr(link, name, 0.0)]
                    if link.weight or not names:
                        names.append(GeneGates.VALUE)
                    found += [
                        (link, name, self.__m_row(slots[target], name), column) for name in names
                    ]
            return found
        except Exception:
            raise
        finally:
            pass
