"""Runs a population of networks on the graphics chip inside the processor."""

import time
from typing import Any

import numpy as np

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.chip_population.utils import KERNEL
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.population_evaluator.utils import (
    Population_Genome_Weights,
    Population_Node_Order,
)
from tools.vad_training.torch_module_host import TorchModuleHost


class ChipPopulation:
    """Calculates the same as PopulationEvaluator, with OpenCL, for networks without gates. It
    returns only how often some neurons were on, which is all that the points need.

    It uses only a graphics chip of AMD that shares its memory with the processor, never another
    card. The work is cut into slices, so the screen stays smooth, with a rest after each.
    """

    UNITS: int = 4  # neurons that are watched: the output and three more
    LABELS: tuple[int, ...] = (0, 1, *(-int(kind) for kind in VoiceKind if kind > 0))
    SLICE_SECONDS: float = 0.08
    REST: float = 0.25  # of the time that a slice took
    VENDOR: str = "Advanced Micro Devices"
    MISSING: str = "There is no AMD graphics chip inside the processor, or its driver is missing."

    def __init__(self, mean: np.ndarray, std: np.ndarray) -> None:
        """Bind the standardisation of the inputs; raises RuntimeError without such a chip."""
        try:
            self.__m_cl: Any = TorchModuleHost().m_require("pyopencl")
            self.m_device: Any = self.s_Device(self.__m_cl)
            self.__m_mean: np.ndarray = np.asarray(mean, dtype=np.float64)
            self.__m_std: np.ndarray = np.asarray(std, dtype=np.float64)
            self.__m_context: Any = self.__m_cl.Context([self.m_device])
            self.__m_queue: Any = self.__m_cl.CommandQueue(self.__m_context)
            self.__m_program: Any = self.__m_cl.Program(self.__m_context, KERNEL).build(options=[
                f"-DMOST={K.MAX_NEURONS + N.OUTPUT_COUNT}", f"-DUNITS={self.UNITS}",
                f"-DGROUPS={len(self.LABELS)}"])
            self.__m_kernel: Any = self.__m_cl.Kernel(self.__m_program, "hear")
            self.__m_networks: tuple[Any, ...] = ()
            self.__m_count: int = 0
            self.__m_scenes: tuple[Any, ...] = ()
            self.__m_shape: tuple[int, int] = (0, 0)  # scenes and hops
            self.__m_held: np.ndarray = np.zeros(len(self.LABELS))
            self.__m_slice: int = 1  # networks at once
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize ChipPopulation: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Device(cl: Any) -> Any:
        """Return the chip inside the processor; raises ValueError when there is none."""
        try:
            for platform in cl.get_platforms():
                if ChipPopulation.VENDOR not in platform.vendor:
                    continue
                for device in platform.get_devices(cl.device_type.GPU):
                    if device.host_unified_memory:
                        return device
            raise ValueError(ChipPopulation.MISSING)
        except cl.Error as exc:
            raise ValueError(ChipPopulation.MISSING) from exc
        finally:
            pass

    def m_name(self) -> str:
        """Return the name of the chip."""
        try:
            return str(getattr(self.m_device, "board_name_amd", "") or self.m_device.name).strip()
        except Exception:
            return self.VENDOR
        finally:
            pass

    def __m_give(self, array: np.ndarray) -> Any:
        """Copy an array to the chip."""
        try:
            flags = self.__m_cl.mem_flags
            return self.__m_cl.Buffer(
                self.__m_context, flags.READ_ONLY | flags.COPY_HOST_PTR,
                hostbuf=np.ascontiguousarray(array))
        except Exception:
            raise
        finally:
            pass

    def m_hear(self, features: np.ndarray, labels: np.ndarray) -> bool:
        """Take the scenes, (scenes, hops, inputs) with a specialist's label for every hop."""
        try:
            sound = ((features - self.__m_mean) / self.__m_std).astype(np.float32)
            groups = np.full(labels.shape, -1, dtype=np.int8)
            for place, label in enumerate(self.LABELS):
                groups[labels == label] = place
            asked = groups[:, K.BURN_IN_HOPS :]
            self.__m_held = np.array([float((asked == place).sum())
                                      for place in range(len(self.LABELS))])
            self.__m_scenes = self.__m_give(sound), self.__m_give(groups)
            self.__m_shape = labels.shape[0], labels.shape[1]
            return True
        except Exception as exc:
            raise ValueError(f"the scenes cannot be used: {exc}") from exc
        finally:
            pass

    def m_held(self) -> np.ndarray:
        """Return how many moments of noise, the own sound and every other voice there are."""
        try:
            return self.__m_held
        except Exception:
            raise
        finally:
            pass

    def m_compile(self, genomes: list[Any]) -> int:
        """Take the networks; the output and the neurons in their "answers" are watched."""
        try:
            starts, firsts, inputs = [0], [0], self.__m_mean.shape[0]
            watched = np.full((len(genomes), self.UNITS), -1, dtype=np.int32)
            bias, leak, layer, source, weight = ([] for _ in range(5))
            for place, genome in enumerate(genomes):
                net = Population_Genome_Weights(
                    genome, self.__m_mean, self.__m_std, N.OUTPUT_COUNT)
                order, nodes = Population_Node_Order(genome, N.OUTPUT_COUNT), net.m_layers.shape[0]
                watch = (N.OPEN, *getattr(genome, "answers", ()))[: self.UNITS]
                watched[place, : len(watch)] = [order.index(key) for key in watch]
                rows, columns = np.nonzero(net.m_weights)
                counts = np.bincount(rows, minlength=nodes)
                firsts += (firsts[-1] + np.cumsum(counts)).tolist()
                bias.append(net.m_bias)
                leak.append(net.m_leak)
                layer.append(net.m_layers)
                source.append(columns)
                weight.append(net.m_weights[rows, columns])
                starts.append(starts[-1] + nodes)
            packed = (
                (starts, np.int32), (watched, np.int32), (np.concatenate(bias), np.float32),
                (np.concatenate(leak), np.float32), (np.concatenate(layer), np.int32),
                (firsts, np.int32), (np.append(np.concatenate(source), inputs), np.int32),
                (np.append(np.concatenate(weight), 0.0), np.float32))
            self.__m_networks = tuple(
                self.__m_give(np.asarray(array, dtype=kind)) for array, kind in packed)
            self.__m_count = len(genomes)
            return starts[-1]
        except Exception as exc:
            raise ValueError(f"the networks cannot be used: {exc}") from exc
        finally:
            pass

    def m_count(self) -> np.ndarray:
        """Run all networks on all scenes; returns (networks, watched neurons, groups): in how
        many moments of a group a neuron was on.
        """
        try:
            cl, (scenes, hops) = self.__m_cl, self.__m_shape
            shape = (self.__m_count, scenes, self.UNITS, len(self.LABELS))
            found = cl.Buffer(self.__m_context, cl.mem_flags.WRITE_ONLY,
                              int(np.prod(shape)) * np.dtype(np.int32).itemsize)
            self.__m_kernel.set_args(
                *self.__m_scenes, *self.__m_networks, found, np.int32(hops),
                np.int32(self.__m_mean.shape[0]), np.int32(K.BURN_IN_HOPS))
            done = 0
            while done < self.__m_count:
                part, began = min(self.__m_slice, self.__m_count - done), time.perf_counter()
                cl.enqueue_nd_range_kernel(
                    self.__m_queue, self.__m_kernel, (part, scenes), None,
                    global_work_offset=(done, 0)).wait()
                spent, done = time.perf_counter() - began, done + part
                self.__m_slice = max(1, min(2 * part + 1, round(
                    part * self.SLICE_SECONDS / max(1e-4, spent))))
                time.sleep(self.REST * spent)
            counts = np.empty(shape, dtype=np.int32)
            cl.enqueue_copy(self.__m_queue, counts, found)
            return np.asarray(counts.sum(axis=1))
        except Exception as exc:
            raise RuntimeError(f"the chip did not finish: {exc}") from exc
        finally:
            pass
