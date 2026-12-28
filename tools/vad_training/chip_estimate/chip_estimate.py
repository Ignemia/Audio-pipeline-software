"""How long a network would take on a small chip."""

from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.gene_gates import GeneGates


class ChipEstimate:
    """One pass, for 20 ms of sound, on one of the two Arm cores of an RP2350 at 150 MHz, whose
    floating point unit calculates in single precision. The bands have to be known already.

    It is calculated from the size, not measured. No table of instruction times of the Cortex-M33
    is public, so the numbers of cycles follow its sibling M4 and plain compiled code: a
    connection of an evolved network looks up where its value comes from, a GRU runs through its
    weights in order. Half or twice the time is possible.
    """

    CHIP: str = "RP2350"
    CLOCK_HZ: float = 150e6
    MEMORY: int = 520 * 1024  # bytes on the chip
    HOP_MS: float = 20.0
    LINK_CYCLES: float = 10.0  # index, value, weight, multiply and add, share of the loop
    DENSE_CYCLES: float = 6.0  # the same without the index
    NEURON_CYCLES: float = 130.0  # tanh and what it keeps of its last answer
    UNIT_CYCLES: float = 350.0  # of a GRU: tanh and two gates
    PASS_CYCLES: float = 400.0  # what every pass takes
    LINK_BYTES: int = 6
    WEIGHT_BYTES: int = 4
    NEURON_BYTES: int = 20

    @staticmethod
    def s_Whole(genome: Any) -> dict[str, Any]:
        """Return all that one pass of an evolved network calculates.

        Trait neurons cost the rating nothing, but the chip has to calculate them.
        """
        try:
            links = sum(
                GeneGates.s_Count(link) for link in genome.connections.values() if link.enabled)
            return {"neurons": len(genome.nodes) - N.OUTPUT_COUNT, "links": links, "wiring": ()}
        except (AttributeError, TypeError) as exc:
            raise ValueError(f"this is not an evolved network: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Milliseconds(size: dict[str, Any] | None) -> float | None:
        """Return the time of a pass; None when the size is not known.

        An evolved network has a wiring in its size, a GRU has none.
        """
        try:
            if not size or size.get("neurons") is None or size.get("links") is None:
                return None
            evolved = size.get("wiring") is not None
            link, neuron = (
                (ChipEstimate.LINK_CYCLES, ChipEstimate.NEURON_CYCLES) if evolved
                else (ChipEstimate.DENSE_CYCLES, ChipEstimate.UNIT_CYCLES))
            cycles = ChipEstimate.PASS_CYCLES + link * size["links"] + neuron * (
                size["neurons"] + 1)
            return float(1000.0 * cycles / ChipEstimate.CLOCK_HZ)
        except (KeyError, TypeError) as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    @staticmethod
    def s_Fits(size: dict[str, Any]) -> bool:
        """Return whether its values fit into the memory of the chip."""
        try:
            link = ChipEstimate.LINK_BYTES if size.get("wiring") is not None else (
                ChipEstimate.WEIGHT_BYTES)
            used = link * size["links"] + ChipEstimate.NEURON_BYTES * size["neurons"]
            return bool(used < ChipEstimate.MEMORY)
        except (KeyError, TypeError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    @staticmethod
    def s_Words(size: dict[str, Any] | None) -> str:
        """Return the time as a text; one that is too slow or too large says so."""
        try:
            size = (size or {}).get("chip") or size  # with what the rating does not count
            time = ChipEstimate.s_Milliseconds(size)
            if size is None or time is None:
                return ""
            if not ChipEstimate.s_Fits(size):
                return "too large"
            return f"\u2248 {time:.3f} ms" if time < 0.1 else f"\u2248 {time:.2f} ms"
        except (TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, "")
        finally:
            pass
