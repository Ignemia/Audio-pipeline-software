"""The time on a chip counts the trait neurons, which the rating leaves free."""

from types import SimpleNamespace

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.chip_estimate import ChipEstimate


class TestChipEstimate:
    """What one pass calculates."""

    def test_trait_neurons_take_time_too(self) -> None:
        """A network of trait neurons alone is not free."""
        try:
            link = SimpleNamespace(enabled=True)
            off = SimpleNamespace(enabled=False)
            genome = SimpleNamespace(
                nodes=dict.fromkeys([*range(N.OUTPUT_COUNT), 900_001, 900_002]),
                connections={(-1, 900_001): link, (900_001, 0): link, (-2, 900_002): off},
                answers=(900_001, 900_002),
            )
            whole = ChipEstimate.s_Whole(genome)
            assert (whole["neurons"], whole["links"]) == (2, 2)
            free = {"neurons": 0, "links": 0, "wiring": ()}
            assert ChipEstimate.s_Words({**free, "chip": whole}) == ChipEstimate.s_Words(whole)
            assert ChipEstimate.s_Words({**free, "chip": whole}) != ChipEstimate.s_Words(free)
        except Exception:
            raise
        finally:
            pass
