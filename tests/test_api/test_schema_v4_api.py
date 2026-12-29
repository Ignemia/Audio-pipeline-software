"""PUT /api/settings schema-stamp contract for the V3 -> V4 migration (Task 12-002B)."""

from pathlib import Path
from typing import Any

from src.api import ApiResponseKeys
from src.config import RuntimeEnvironmentMode, SettingsJsonKeys, SettingsSchemaConstants
from src.dsp_graph import GraphEdge
from tests.support.api_harness import ApiHarness
from tests.support.schema_v4_api_constants import SchemaV4ApiConstants


class TestSchemaV4ApiStampContract:
    """A client echoing the current schema_version is never re-migrated; legacy stamps are."""

    @classmethod
    def c_TrimmedDoc(cls, h: ApiHarness, stamp: int) -> dict[str, object]:
        """Fetch settings doc via GET /api/settings and stamp with ``stamp`` and trimmed DAG."""
        try:
            code, resp = h.m_request_json("GET", "/api/settings")
            assert code == 200
            saved = resp["data"][ApiResponseKeys.SETTINGS]
            doc: dict[str, object] = dict(saved)
            doc[SettingsJsonKeys.SCHEMA_VERSION] = stamp
            doc[SettingsJsonKeys.GRAPH] = {
                SettingsJsonKeys.ACTIVE_NODES: list(SchemaV4ApiConstants.TRIMMED_NODES),
                SettingsJsonKeys.EDGES: [
                    GraphEdge(src, dst).m_to_dict()
                    for src, dst in SchemaV4ApiConstants.TRIMMED_EDGES
                ],
            }
            return doc
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_PutAndReadActiveNodes(
        cls, h: ApiHarness, doc: dict[str, object]
    ) -> list[Any]:
        """PUT settings payload and extract resulting active_nodes list."""
        try:
            code, put_res = h.m_request_json("PUT", "/api/settings", {"settings": doc})
            assert code == 200
            saved = put_res["data"][ApiResponseKeys.SETTINGS]
            return list(saved[SettingsJsonKeys.GRAPH][SettingsJsonKeys.ACTIVE_NODES])
        except Exception:
            raise
        finally:
            pass

    def test_current_stamp_keeps_user_trimmed_chain_and_legacy_stamp_upgrades_it(
        self,
        tmp_path: Path,
    ) -> None:
        """Verify current-version stamps preserve trimmed DAGs while V3 stamps upgrade."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION)
        try:
            current = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            kept = self.c_PutAndReadActiveNodes(h, self.c_TrimmedDoc(h, current))
            assert kept == list(SchemaV4ApiConstants.TRIMMED_NODES)

            upgraded = self.c_PutAndReadActiveNodes(
                h, self.c_TrimmedDoc(h, 3)
            )
            assert upgraded == SchemaV4ApiConstants.CHAINED_NODES
        except Exception:
            raise
        finally:
            h.m_shutdown()

    def test_a_document_without_a_stamp_is_not_upgraded(self, tmp_path: Path) -> None:
        """The values of today are saved as they are, not taken for those of the first version."""
        h = ApiHarness(tmp_path / "cfg", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION)
        try:
            _, resp = h.m_request_json("GET", "/api/settings")
            document = resp["data"][ApiResponseKeys.SETTINGS]
            nodes = document[SettingsJsonKeys.NODES]
            nodes["denoise"]["params"].update({"model": "dpdfnet8", "device": "cpu"})
            del document[SettingsJsonKeys.SCHEMA_VERSION]
            code, answer = h.m_request_json("PUT", "/api/settings", {"settings": document})
            assert code == 200, answer
            assert answer["data"][ApiResponseKeys.SETTINGS][SettingsJsonKeys.NODES] == nodes
        except Exception:
            raise
        finally:
            h.m_shutdown()
