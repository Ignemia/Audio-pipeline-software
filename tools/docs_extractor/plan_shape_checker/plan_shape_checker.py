"""Checks the fields and field types of a plan document against what the page reads."""

from typing import ClassVar


class PlanShapeChecker:
    """Compares the lists of a plan document with the types in the page's plan.ts."""

    TOP_TEXT_FIELDS: ClassVar[tuple[str, ...]] = ("title", "summary", "version")
    # Per list of the document the fields of one entry: plain texts, lists of texts, and lists of
    # further entries whose own fields stand under the inner name.
    TEXT_FIELDS: ClassVar[dict[str, tuple[str, ...]]] = {
        "classes": ("name", "stereotype", "change", "layer", "module", "doc"),
        "methods": ("name", "signature", "doc"),
        "relations": ("src", "dst", "kind", "label"),
        "sequences": ("id", "title"),
        "messages": ("from", "to", "text", "note"),
        "steps": ("id", "title", "layer", "gate"),
        "tests": ("id", "file", "name", "verifies", "threshold", "status"),
        "decisions": ("id", "text"),
    }
    TEXT_LIST_FIELDS: ClassVar[dict[str, tuple[str, ...]]] = {
        "classes": ("attributes",),
        "sequences": ("participants",),
        "steps": ("files", "tests"),
    }
    ENTRY_LIST_FIELDS: ClassVar[dict[str, tuple[str, ...]]] = {
        "classes": ("methods",),
        "sequences": ("messages",),
    }
    DOC_LISTS: ClassVar[tuple[str, ...]] = (
        "classes",
        "relations",
        "sequences",
        "steps",
        "tests",
        "decisions",
    )

    def m_check(self, doc: dict[str, object]) -> list[str]:
        """Return one error per wrongly typed text on top and field of the document's lists."""
        try:
            errors = [
                f"{field} must be a text"
                for field in self.TOP_TEXT_FIELDS
                if not isinstance(doc.get(field), str)
            ]
            for list_name in self.DOC_LISTS:
                errors.extend(self.__m_check_list(list_name, doc.get(list_name), list_name))
            return errors
        except Exception as exc:
            raise RuntimeError(f"Cannot check the shape of the plan: {exc}") from exc
        finally:
            pass

    def __m_check_list(self, list_name: str, entries: object, place: str) -> list[str]:
        """Return the errors of one list of entries; place says where it stands."""
        try:
            if not isinstance(entries, list):
                return [f"{place} must be a list"]
            errors: list[str] = []
            for position, entry in enumerate(entries):
                if not isinstance(entry, dict):
                    errors.append(f"{place}[{position}] must be an object, not '{entry}'")
                    continue
                own_name = entry.get("name") or entry.get("id") or position
                errors.extend(self.__m_check_entry(list_name, entry, f"{place} '{own_name}'"))
            return errors
        except Exception:
            raise
        finally:
            pass

    def __m_check_entry(self, list_name: str, entry: dict[str, object], place: str) -> list[str]:
        """Return the errors of one entry and of the entries inside it."""
        try:
            errors = [
                f"{place}: {field} must be a text"
                for field in self.TEXT_FIELDS[list_name]
                if not isinstance(entry.get(field), str)
            ]
            for field in self.TEXT_LIST_FIELDS.get(list_name, ()):
                texts = entry.get(field)
                if not isinstance(texts, list) or not all(isinstance(text, str) for text in texts):
                    errors.append(f"{place}: {field} must be a list of texts")
            for field in self.ENTRY_LIST_FIELDS.get(list_name, ()):
                errors.extend(self.__m_check_list(field, entry.get(field), f"{place}: {field}"))
            return errors
        except Exception:
            raise
        finally:
            pass
