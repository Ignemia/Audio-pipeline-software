"""One hand-made network on its way into the next generation."""

from typing import Any

from tools.vad_training.child_mutation import ChildMutation


class ManualChildRequest:
    """By default one exact copy that replaces a child of the lowest-scoring parents.

    With per_batch the number of copies counts for every batch of the generation. variant_step
    above 0 varies only the values of the extra copies, by that share, and keeps their links.
    mutation says how the extra copies change; without it they get NEAT's own mutation.
    hand_made=False is for networks passed on between runs: they do not mark a run as edited.
    With a mate only children of the two join, built on the mate: the network itself stays out.
    """

    REPLACE_LOWEST: str = "lowest"
    REPLACE_RANDOM: str = "random"

    def __init__(
        self,
        genome: Any,
        parent_id: int,
        copies: int = 1,
        mutate_copies: bool = True,
        keep_generations: int = 0,
        replace: str = REPLACE_LOWEST,
        note: str = "",
        per_batch: bool = False,
        variant_step: float = 0.0,
        hand_made: bool = True,
        mutation: ChildMutation | None = None,
        mate: Any = None,
    ) -> None:
        """Store the edited network and how it should enter the population."""
        try:
            self.m_genome: Any = genome
            self.m_parent_id: int = parent_id
            self.m_copies: int = max(1, copies)
            self.m_mutate_copies: bool = mutate_copies
            self.m_keep_generations: int = max(0, keep_generations)
            self.m_replace: str = replace
            self.m_note: str = note
            self.m_per_batch: bool = per_batch
            self.m_variant_step: float = variant_step
            self.m_hand_made: bool = hand_made
            self.m_mutation: ChildMutation | None = mutation
            self.m_mate: Any = mate
        except Exception as exc:
            raise RuntimeError("Failed to initialize ManualChildRequest") from exc
        finally:
            pass
