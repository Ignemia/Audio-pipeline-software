"""Aggregate root holding the complete serializable workstation configuration."""

from src import AppMetadata
from src.common import NodeIdNormalizer
from src.config.eq_preset_library_model import EqPresetLibraryModel
from src.config.global_settings_model import GlobalSettingsModel
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.ui_window_settings import UiWindowSettings
from src.dsp_graph import AuditionSelection, GraphConstants, GraphEdge


class UserSettingsDocument:
    """Aggregate root holding the complete serializable workstation configuration."""

    def __init__(
        self,
        schema_version: int,
        app_version: str,
        saved_at_iso: str,
        global_settings: GlobalSettingsModel,
        nodes: dict[str, NodeSettingsModel],
        active_nodes: list[str],
        edges: list[GraphEdge],
        node_positions: dict[str, NodePosition2D],
        audition: AuditionSelection,
        ui: UiWindowSettings,
        eq_presets: EqPresetLibraryModel | None = None,
    ) -> None:
        """Initialize complete UserSettingsDocument aggregate."""
        try:
            self.__m_schema_version: int = schema_version
            self.__m_app_version: str = app_version
            self.__m_saved_at_iso: str = saved_at_iso
            self.__m_global_settings: GlobalSettingsModel = global_settings
            self.__m_nodes: dict[str, NodeSettingsModel] = dict(nodes)
            self.__m_active_nodes: list[str] = list(dict.fromkeys(active_nodes))
            self.__m_edges: list[GraphEdge] = list(edges)
            self.__m_node_positions: dict[str, NodePosition2D] = dict(node_positions)
            self.__m_audition: AuditionSelection = audition
            self.__m_ui: UiWindowSettings = ui
            self.__m_eq_presets: EqPresetLibraryModel = eq_presets or EqPresetLibraryModel()
        except Exception as exc:
            raise ValueError("Failed to initialize UserSettingsDocument") from exc
        finally:
            pass

    def m_get_schema_version(self) -> int:
        """Return settings schema version."""
        try:
            return self.__m_schema_version
        except Exception:
            return SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
        finally:
            pass

    def m_get_app_version(self) -> str:
        """Return application SemVer string."""
        try:
            return self.__m_app_version
        except Exception:
            return AppMetadata.VERSION
        finally:
            pass

    def m_get_saved_at_iso(self) -> str:
        """Return UTC ISO-8601 timestamp of last persistence."""
        try:
            return self.__m_saved_at_iso
        except Exception:
            return ""
        finally:
            pass

    def m_get_global_settings(self) -> GlobalSettingsModel:
        """Return global settings snapshot."""
        try:
            return self.__m_global_settings
        except Exception:
            return GlobalSettingsModel()
        finally:
            pass

    def m_get_nodes(self) -> dict[str, NodeSettingsModel]:
        """Return the map of node_id -> NodeSettingsModel; the models cannot be changed."""
        try:
            return dict(self.__m_nodes)
        except Exception as exc:
            raise RuntimeError("Failed to read the node settings") from exc
        finally:
            pass

    def m_get_active_nodes(self) -> list[str]:
        """Return ordered list of active canvas node IDs."""
        try:
            return list(self.__m_active_nodes)
        except Exception as exc:
            raise RuntimeError("Failed to read the active nodes") from exc
        finally:
            pass

    def m_get_edges(self) -> list[GraphEdge]:
        """Return list of directed graph edges."""
        try:
            return list(self.__m_edges)
        except Exception as exc:
            raise RuntimeError("Failed to read the graph edges") from exc
        finally:
            pass

    def m_get_node_positions(self) -> dict[str, NodePosition2D]:
        """Return copy of 2D canvas positions keyed by DOM node ID."""
        try:
            return dict(self.__m_node_positions)
        except Exception as exc:
            raise RuntimeError("Failed to read the card places") from exc
        finally:
            pass

    def m_get_audition(self) -> AuditionSelection:
        """Return active audition selection."""
        try:
            return self.__m_audition
        except Exception:
            return AuditionSelection()
        finally:
            pass

    def m_get_ui(self) -> UiWindowSettings:
        """Return desktop window dimensions."""
        try:
            return self.__m_ui
        except Exception:
            return UiWindowSettings()
        finally:
            pass

    def m_get_eq_presets(self) -> EqPresetLibraryModel:
        """Return the own and hidden equalizer presets."""
        try:
            return self.__m_eq_presets
        except Exception:
            return EqPresetLibraryModel()
        finally:
            pass

    def m_with_updates(
        self,
        saved_at_iso: str | None = None,
        global_settings: GlobalSettingsModel | None = None,
        nodes: dict[str, NodeSettingsModel] | None = None,
        active_nodes: list[str] | None = None,
        edges: list[GraphEdge] | None = None,
        node_positions: dict[str, NodePosition2D] | None = None,
        audition: AuditionSelection | None = None,
        ui: UiWindowSettings | None = None,
        eq_presets: EqPresetLibraryModel | None = None,
        app_version: str | None = None,
    ) -> "UserSettingsDocument":
        """Return a UserSettingsDocument with the supplied sections replaced."""
        try:
            return UserSettingsDocument(
                schema_version=self.__m_schema_version,
                app_version=self.__m_app_version if app_version is None else app_version,
                saved_at_iso=(
                    saved_at_iso if saved_at_iso is not None else self.__m_saved_at_iso
                ),
                global_settings=(
                    global_settings
                    if global_settings is not None
                    else self.__m_global_settings
                ),
                nodes=nodes if nodes is not None else self.__m_nodes,
                active_nodes=(
                    active_nodes if active_nodes is not None else self.__m_active_nodes
                ),
                edges=edges if edges is not None else self.__m_edges,
                node_positions=(
                    node_positions if node_positions is not None else self.__m_node_positions
                ),
                audition=audition if audition is not None else self.__m_audition,
                ui=ui if ui is not None else self.__m_ui,
                eq_presets=eq_presets if eq_presets is not None else self.__m_eq_presets,
            )
        except Exception as exc:
            raise RuntimeError("Failed to change the settings document") from exc
        finally:
            pass

    def m_with_saved_timestamp(self, saved_at_iso: str) -> "UserSettingsDocument":
        """Return a document stamped with the save time and the version of the app that saves."""
        try:
            return self.m_with_updates(
                saved_at_iso=saved_at_iso, app_version=AppMetadata.VERSION
            )
        except Exception as exc:
            raise RuntimeError("Failed to stamp the settings document") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize complete settings document to canonical JSON dictionary."""
        try:
            return {
                SettingsJsonKeys.SCHEMA_VERSION: self.__m_schema_version,
                SettingsJsonKeys.APP_VERSION: self.__m_app_version,
                SettingsJsonKeys.SAVED_AT_ISO: self.__m_saved_at_iso,
                SettingsJsonKeys.GLOBAL: self.__m_global_settings.m_to_dict(),
                SettingsJsonKeys.NODES: {
                    node_id: model.m_to_dict() for node_id, model in self.__m_nodes.items()
                },
                SettingsJsonKeys.GRAPH: {
                    SettingsJsonKeys.ACTIVE_NODES: list(self.__m_active_nodes),
                    SettingsJsonKeys.EDGES: [edge.m_to_dict() for edge in self.__m_edges],
                    SettingsJsonKeys.AUDITION: self.__m_audition.m_to_dict(),
                },
                SettingsJsonKeys.LAYOUT: {
                    SettingsJsonKeys.NODE_POSITIONS: {
                        dom_id: place.m_to_dict()
                        for dom_id, place in self.__m_node_positions.items()
                    }
                },
                SettingsJsonKeys.UI: self.__m_ui.m_to_dict(),
                SettingsJsonKeys.EQ_PRESETS: self.__m_eq_presets.m_to_dict(),
            }
        except Exception as exc:
            raise RuntimeError("Failed to serialize the settings document") from exc
        finally:
            pass

    @staticmethod
    def s_NormalizeActiveNodes(raw_active: list[object]) -> list[str]:
        """Normalize active node IDs and guarantee mandatory input/output endpoints."""
        try:
            cleaned = [
                NodeIdNormalizer.s_Normalize(item)
                for item in raw_active
                if isinstance(item, str) and item.strip()
            ]
            for required_id in (GraphConstants.INPUT_NODE_ID, GraphConstants.OUTPUT_NODE_ID):
                if required_id not in cleaned:
                    cleaned.append(required_id)
            return list(dict.fromkeys(cleaned))
        except Exception as exc:
            raise RuntimeError("Failed to normalize the active nodes") from exc
        finally:
            pass
