"""One GRU on its way into the next generation."""

from typing import Any


class GruChild:
    """Its values, its error on the development scenes, and where it comes from."""

    def __init__(
        self, values: dict[str, Any], error: float, origin: str,
        parents: tuple[str, ...] = (), way: str = "",
    ) -> None:
        """Bind everything; way is how it was made: "", "average", "joined" or "changed"."""
        try:
            self.m_values: dict[str, Any] = values
            self.m_error: float = error
            self.m_origin: str = origin
            self.m_parents: tuple[str, ...] = parents or (origin,)
            self.m_way: str = way
        except Exception as exc:
            raise RuntimeError("Failed to initialize GruChild") from exc
        finally:
            pass
