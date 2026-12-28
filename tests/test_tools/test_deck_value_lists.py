"""The value lists of the deck data are the same in the Python tool and in the page."""

import re
from enum import StrEnum
from pathlib import Path

from tools.docs_extractor.enums import (
    CfgNodeKind,
    ClassEdgeKind,
    MilestoneStatus,
    PlanChange,
    PlanRelationKind,
    PlanStatus,
    PlanStereotype,
    PlanTestStatus,
)

_TYPES_DIR = Path(__file__).resolve().parents[2] / "frontend" / "docs-deck" / "src" / "types"


class TestDeckValueLists:
    """A value added on one side only would pass --verify and have no colour in the page."""

    @staticmethod
    def c_UnionValues(file_name: str, type_name: str) -> list[str]:
        """Return the quoted values of one TypeScript union type, in their order."""
        try:
            text = (_TYPES_DIR / file_name).read_text(encoding="utf-8")
            found = re.search(rf"export type {type_name} =([^;]+);", text)
            assert found, f"{type_name} is not a union in {file_name}"
            return re.findall(r"'([^']*)'", found.group(1))
        except Exception:
            raise
        finally:
            pass

    def test_the_deck_value_lists_match_the_page(self) -> None:
        """Each enum of the generated data holds exactly the values of its union in deck.ts."""
        try:
            pairs: tuple[type[StrEnum], ...] = (CfgNodeKind, ClassEdgeKind, MilestoneStatus)
            for enum_type in pairs:
                values = [member.value for member in enum_type]
                assert self.c_UnionValues("deck.ts", enum_type.__name__) == values
        except Exception:
            raise
        finally:
            pass

    def test_plan_value_lists_match_the_page(self) -> None:
        """Each plan enum holds exactly the values of its union in plan.ts."""
        try:
            pairs: tuple[type[StrEnum], ...] = (
                PlanStatus,
                PlanStereotype,
                PlanChange,
                PlanRelationKind,
                PlanTestStatus,
            )
            for enum_type in pairs:
                values = [member.value for member in enum_type]
                assert self.c_UnionValues("plan.ts", enum_type.__name__) == values
        except Exception:
            raise
        finally:
            pass
