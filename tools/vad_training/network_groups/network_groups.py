"""The groups that train side by side, each small enough for its share of the graphics card."""

import math
from collections.abc import Iterator
from typing import Any

from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K


class NetworkGroups:
    """A training step keeps every value of every hop, so large networks train in smaller groups.

    Each network learns the same in a small group as in a large one. What a group took is given
    back to the card before the next, so that a run never holds its largest moment for good.
    """

    MEGABYTE: int = 2**20

    def __init__(self, torch: Any, inputs: int, device: Any) -> None:
        """Bind what every group is built with."""
        try:
            self.__m_torch: Any = torch
            self.__m_inputs: int = inputs
            self.__m_device: Any = device
        except Exception as exc:
            raise RuntimeError("Failed to initialize NetworkGroups") from exc
        finally:
            pass

    @staticmethod
    def s_Excerpt(hops: int, seconds: float) -> int:
        """Return how many hops of a scene one training step hears."""
        try:
            return min(hops, round(seconds * K.SAMPLE_RATE / K.HOP_SAMPLES))
        except Exception:
            raise
        finally:
            pass

    def m_groups(
        self, family: list[Any], size: int, step: tuple[int, int], megabytes: float
    ) -> Iterator[EvolvedTorchNetwork]:
        """Yield the family in groups of at most size networks that fit into megabytes.

        step is the number of scenes and hops of a training step. One network alone always trains.
        """
        try:
            waiting = [family[first : first + size] for first in range(0, len(family), size)]
            while waiting:
                members = waiting.pop(0)
                network = EvolvedTorchNetwork(
                    self.__m_torch, members, self.__m_inputs, self.__m_device
                )
                parts = math.ceil(network.m_get_memory(*step) / (megabytes * self.MEGABYTE))
                if parts > 1 and len(members) > 1:
                    part = math.ceil(len(members) / parts)
                    halves = [members[at : at + part] for at in range(0, len(members), part)]
                    waiting[:0] = halves
                    continue
                yield network
                del network
                if str(self.__m_device).startswith("cuda"):
                    self.__m_torch.cuda.empty_cache()
        except Exception as exc:
            raise ValueError(f"networks cannot be grouped: {exc}") from exc
        finally:
            pass
