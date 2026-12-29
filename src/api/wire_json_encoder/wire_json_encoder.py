"""The JSON text of everything the server sends: REST answers and stream frames."""

import json
import math
from typing import Any


class WireJsonEncoder:
    """Writes JSON a browser can parse: NaN and infinity leave as null."""

    @staticmethod
    def c_Sanitize(value: Any) -> Any:
        """Replace NaN and infinity by None (recursively)."""
        try:
            if isinstance(value, float):
                return value if math.isfinite(value) else None
            if isinstance(value, dict):
                return {key: WireJsonEncoder.c_Sanitize(item) for key, item in value.items()}
            if isinstance(value, (list, tuple)):
                return [WireJsonEncoder.c_Sanitize(item) for item in value]
            return value
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_Encode(value: object, indent: int | None = None) -> str:
        """Return the JSON text, compact without an indent; TypeError for a foreign type."""
        try:
            return json.dumps(
                WireJsonEncoder.c_Sanitize(value),
                indent=indent,
                separators=(",", ":") if indent is None else None,
                allow_nan=False,
            )
        except Exception:
            raise
        finally:
            pass
