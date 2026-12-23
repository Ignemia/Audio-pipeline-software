"""DOM-to-canonical node ID normalization helper."""


class NodeIdNormalizer:
    """Converts mockup DOM ids (e.g. 'node-anc-input') to canonical node ids ('anc_input')."""

    NODE_DOM_PREFIX: str = "node-"
    DOM_SEPARATOR: str = "-"
    ID_SEPARATOR: str = "_"

    @staticmethod
    def s_Normalize(raw_id: str) -> str:
        """Strip the DOM prefix and replace dashes with underscores."""
        try:
            cleaned = raw_id.strip()
            prefix = NodeIdNormalizer.NODE_DOM_PREFIX
            if cleaned.startswith(prefix):
                cleaned = cleaned[len(prefix) :]
            return cleaned.replace(
                NodeIdNormalizer.DOM_SEPARATOR,
                NodeIdNormalizer.ID_SEPARATOR,
            )
        except Exception:
            return raw_id
        finally:
            pass
