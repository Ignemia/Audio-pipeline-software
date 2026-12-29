"""DOM-to-canonical node ID normalization helper."""


class NodeIdNormalizer:
    """Converts the web app's node names ('node-anc-input') to canonical ids ('anc_input')."""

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

    @staticmethod
    def s_ToDomNodeId(raw_id: str) -> str:
        """Convert a canonical id ('anc_input') into the web app's name ('node-anc-input')."""
        try:
            norm = NodeIdNormalizer.s_Normalize(raw_id)
            hyphenated = norm.replace(
                NodeIdNormalizer.ID_SEPARATOR,
                NodeIdNormalizer.DOM_SEPARATOR,
            )
            return f"{NodeIdNormalizer.NODE_DOM_PREFIX}{hyphenated}"
        except Exception:
            return f"{NodeIdNormalizer.NODE_DOM_PREFIX}{raw_id}"
        finally:
            pass
