"""PUT /api/settings schema-stamp contract for the V3 -> V4 migration (Task 12-002B)."""

from pathlib import Path

from src.api.controllers import ApiResponseKeys
from src.config.schema import SettingsJsonKeys, SettingsSchemaConstants
from src.dsp_graph import GraphEdge
from tests.test_api.test_settings_api import PersistentApiHarness


class SchemaV4ApiConstants:
    """Topologies used by the stamp contract."""

    TRIMMED_NODES: tuple = ("input", "aec", "gate", "output")
    TRIMMED_EDGES: tuple = (("input", "aec"), ("aec", "gate"), ("gate", "output"))
    CHAINED_NODES: list = ["input", "aec", "gate", "comp", "limiter", "output"]


class TestSchemaV4ApiStampContract:
    """A client echoing the current schema_version is never re-migrated; legacy stamps are."""

    @classmethod
    def _trimmed_doc(cls, h: PersistentApiHarness, stamp: int) -> dict[str, object]:
        code, resp = h.request_json("GET", "/api/settings")
        assert code == 200
        saved = resp["data"][ApiResponseKeys.SETTINGS]  # type: ignore[index]
        doc = dict(saved)  # type: ignore[arg-type]
        doc[SettingsJsonKeys.SCHEMA_VERSION] = stamp
        doc[SettingsJsonKeys.GRAPH] = {
            SettingsJsonKeys.ACTIVE_NODES: list(SchemaV4ApiConstants.TRIMMED_NODES),
            SettingsJsonKeys.EDGES: [
                GraphEdge(src, dst).m_to_dict() for src, dst in SchemaV4ApiConstants.TRIMMED_EDGES
            ],
        }
        return doc

    @classmethod
    def _put_and_read_active_nodes(cls, h: PersistentApiHarness, doc: dict[str, object]) -> list:
        code, put_res = h.request_json("PUT", "/api/settings", {"settings": doc})
        assert code == 200
        saved = put_res["data"][ApiResponseKeys.SETTINGS]  # type: ignore[index]
        return saved[SettingsJsonKeys.GRAPH][SettingsJsonKeys.ACTIVE_NODES]  # type: ignore[index]

    def test_current_stamp_keeps_user_trimmed_chain_and_legacy_stamp_upgrades_it(
        self,
        tmp_path: Path,
    ) -> None:
        h = PersistentApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            current = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            kept = self._put_and_read_active_nodes(h, self._trimmed_doc(h, current))
            assert kept == list(SchemaV4ApiConstants.TRIMMED_NODES)

            upgraded = self._put_and_read_active_nodes(
                h, self._trimmed_doc(h, SettingsSchemaConstants.SCHEMA_V3)
            )
            assert upgraded == SchemaV4ApiConstants.CHAINED_NODES
        finally:
            h.shutdown()
