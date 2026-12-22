"""One hand-made network on its way into the next generation."""

from typing import Any


class ManualChildRequest:
    """By default one exact copy that replaces a child of the lowest-scoring parents."""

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
        except Exception as exc:
            raise RuntimeError("Failed to initialize ManualChildRequest") from exc
        finally:
            pass
