"""GRU layers of any width with a linear layer for the answers."""

from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.network_shape import NetworkShape


class GruStack:
    """The values have the names of a PyTorch GRU with several layers (weight_ih_l0 and so on),

    but every layer may have another width. On the graphics card training runs in half precision,
    which takes about half the time; judging does not.
    """

    PARTS: tuple[str, ...] = ("weight_ih", "weight_hh", "bias_ih", "bias_hh")
    STEP_BUDGET: int = 256 * 256  # scenes times units a training step keeps on the card at once

    def __init__(
        self, torch: Any, widths: tuple[int, ...], dropout: float = 0.0, device: Any = "cpu"
    ) -> None:
        """Build the layers with random values; dropout is the share of units switched off."""
        try:
            self.__m_torch: Any = torch
            self.__m_dropout: float = dropout
            self.__m_trains: bool = False
            self.m_traits: int = 0  # trait units: the outputs after the gate, then the gate
            self.__m_heard: Any = None  # what they said in the last run
            self.m_widths: tuple[int, ...] = tuple(widths)
            self.m_is_fast: bool = "cuda" in str(device)
            sizes = (NetworkShape.s_Inputs(), *widths)
            self.__m_layers: list[Any] = [
                torch.nn.GRU(before, own, 1, batch_first=True).to(device)
                for before, own in zip(sizes, sizes[1:], strict=False)
            ]
            self.__m_head: Any = torch.nn.Linear(widths[-1], N.OUTPUT_COUNT).to(device)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize GruStack: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Widths(values: dict[str, Any]) -> tuple[int, ...]:
        """Return the units of every layer of stored values."""
        try:
            gru = values["gru"]
            count = sum(1 for name in gru if name.startswith("weight_hh"))
            return tuple(int(gru[f"weight_hh_l{layer}"].shape[1]) for layer in range(count))
        except (KeyError, AttributeError) as exc:
            raise ValueError(f"these are not the values of a GRU: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Open(torch: Any, values: dict[str, Any], device: Any, dropout: float = 0.0) -> "GruStack":
        """Return the network of stored values."""
        try:
            stack = GruStack(torch, GruStack.s_Widths(values), dropout, device)
            stack.m_load(values)
            return stack
        except Exception:
            raise
        finally:
            pass

    def m_parameters(self) -> list[Any]:
        """Return everything that training changes."""
        try:
            modules = (*self.__m_layers, self.__m_head)
            return [value for module in modules for value in module.parameters()]
        except Exception:
            raise
        finally:
            pass

    def m_load(self, values: dict[str, Any]) -> bool:
        """Take over values of the same widths."""
        try:
            for place, layer in enumerate(self.__m_layers):
                layer.load_state_dict(
                    {f"{part}_l0": values["gru"][f"{part}_l{place}"] for part in self.PARTS}
                )
            self.__m_head.load_state_dict(values["head"])
            self.m_traits = int(values.get("traits", self.m_traits))
            return True
        except Exception as exc:
            raise ValueError(f"the values do not fit this GRU: {exc}") from exc
        finally:
            pass

    def m_start_traits(self, count: int) -> bool:
        """Take the first outputs after the gate as trait units, 2 or 3, started so that the
        gate still decides as the gate's own weights did.
        """
        try:
            with self.__m_torch.no_grad():
                weight, bias = self.__m_head.weight, self.__m_head.bias
                for place in range(1, 1 + count):
                    sign = 1.0 if place == 1 else -1.0
                    weight[place] = sign * weight[0]
                    bias[place] = sign * bias[0]
            self.m_traits = count
            return True
        except Exception as exc:
            raise ValueError(f"no trait units: {exc}") from exc
        finally:
            pass

    def m_job_loss(self, kinds: Any, weight: float) -> Any:
        """Return what the trait units missed of their jobs in the last run, times weight."""
        try:
            if self.__m_heard is None or weight <= 0.0:
                return 0.0
            burn = K.BURN_IN_HOPS
            return weight * AnswerNeurons.s_Loss(
                self.__m_torch, self.__m_heard[None, :, burn:], kinds[:, burn:])
        except Exception:
            raise
        finally:
            pass

    def m_values(self) -> dict[str, Any]:
        """Return a copy of the values."""
        try:
            gru = {
                f"{part}_l{place}": layer.state_dict()[f"{part}_l0"].detach().clone()
                for place, layer in enumerate(self.__m_layers) for part in self.PARTS
            }
            head = {name: value.detach().clone()
                    for name, value in self.__m_head.state_dict().items()}
            made: dict[str, Any] = {"gru": gru, "head": head}
            if self.m_traits:
                made["traits"] = self.m_traits
            return made
        except Exception:
            raise
        finally:
            pass

    def m_practise(self, on: bool) -> bool:
        """Switch random gaps and half precision on for training and off for judging."""
        try:
            self.__m_trains = on
            for layer in self.__m_layers:
                layer.train(on)
            return on
        except Exception:
            raise
        finally:
            pass

    def m_layers(self, sound: Any) -> list[Any]:
        """Return what the units of every layer say, (scenes, hops, units) each."""
        try:
            torch, found = self.__m_torch, []
            half = self.m_is_fast and self.__m_trains
            with torch.autocast("cuda", dtype=torch.float16, enabled=half):
                for layer in self.__m_layers:
                    sound = layer(sound)[0]
                    if self.__m_trains and self.__m_dropout:
                        sound = torch.nn.functional.dropout(sound, self.__m_dropout)
                    found.append(sound)
            return found
        except Exception:
            raise
        finally:
            pass

    def m_forward(self, sound: Any) -> Any:
        """Return (scenes, hops, outputs) values in (-1, 1) for (scenes, hops, bands).

        A training step of a large network goes through the card a few scenes at a time: only the
        outputs are kept, and every part is worked out again for its gradients.
        """
        try:
            torch = self.__m_torch
            parts = -(-sound.shape[0] * sum(self.m_widths) // self.STEP_BUDGET)
            if parts < 2 or not (self.m_is_fast and self.__m_trains and torch.is_grad_enabled()):
                found = self.__m_answers(sound)
            else:
                found = torch.cat([
                    torch.utils.checkpoint.checkpoint(
                        self.__m_answers, part, use_reentrant=False)
                    for part in sound.chunk(parts)
                ])
            count = self.m_traits
            self.__m_heard = found[..., 1 : 1 + count] if count else None
            return found
        except Exception:
            raise
        finally:
            pass

    def __m_answers(self, sound: Any) -> Any:
        """Return the answers for these scenes in one go."""
        try:
            torch = self.__m_torch
            made = torch.tanh(self.__m_head(self.m_layers(sound)[-1].float()))
            if not self.m_traits:
                return made
            # "own sound" opens, the refusing units shut: the gate hears nothing else
            refused = torch.relu(made[..., 2 : 1 + self.m_traits]).sum(dim=-1, keepdim=True)
            gate = torch.tanh(2.0 * (made[..., 1:2] - refused))
            return torch.cat([gate, made[..., 1:]], dim=-1)
        except Exception:
            raise
        finally:
            pass
