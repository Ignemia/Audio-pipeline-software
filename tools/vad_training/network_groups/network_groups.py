"""The groups that train side by side, each within its share of the graphics card."""

import math
from collections.abc import Iterator
from typing import Any

from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.run_activity import RunActivity


class NetworkGroups:
    """A training step would keep every value of every hop, which large groups cannot afford.

    Then only the values between segments of the hops are kept and each segment is calculated
    once more on the way back: the same result, about a third more time, a fraction of the
    memory. What a group took is given back to the card before the next one.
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
        """Yield the family in groups of at most size networks, each set to stay near megabytes.

        step is the number of scenes and hops of a training step. A group that would take more
        cuts the hops of a step into that many segments.
        """
        try:
            for first in range(0, len(family), size):
                last = min(first + size, len(family))
                RunActivity.s_Say(f"training networks {first + 1} to {last} of {len(family)}")
                network = EvolvedTorchNetwork(
                    self.__m_torch, family[first : first + size], self.__m_inputs, self.__m_device
                )
                parts = math.ceil(network.m_get_memory(*step) / (megabytes * self.MEGABYTE))
                network.m_set_segments(min(parts, step[1]))
                yield network
                del network
                if str(self.__m_device).startswith("cuda"):
                    self.__m_torch.cuda.empty_cache()
        except Exception as exc:
            raise ValueError(f"networks cannot be grouped: {exc}") from exc
        finally:
            pass
