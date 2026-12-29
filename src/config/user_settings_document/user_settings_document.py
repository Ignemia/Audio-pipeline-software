"""Aggregate root holding the complete serializable workstation configuration."""

from src import AppMetadata
from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.eq_preset_library_model import EqPresetLibraryModel
from src.config.eq_preset_section_reader import EqPresetSectionReader
from src.config.global_settings_model import GlobalSettingsModel
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_schema_migrator import SettingsSchemaMigrator
from src.config.ui_window_settings import UiWindowSettings
from src.config.user_settings_document.utils import (
    Config_Normalize_Active_Nodes,
    Config_Parse_Graph_Section,
    Config_Parse_Layout_And_Ui,
    Config_Parse_Nodes_Section,
)
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AuditionSelection, GraphEdge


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
            self.__m_nodes: dict[str, NodeSettingsModel] = {
                node_id: model.m_clone() for node_id, model in nodes.items()
            }
            self.__m_active_nodes: list[str] = list(dict.fromkeys(active_nodes))
            self.__m_edges: list[GraphEdge] = list(edges)
            self.__m_node_positions: dict[str, NodePosition2D] = {
                dom_id: NodePosition2D(place.m_get_x(), place.m_get_y())
                for dom_id, place in node_positions.items()
            }
            self.__m_audition: AuditionSelection = audition
            self.__m_ui: UiWindowSettings = UiWindowSettings(ui.m_get_width(), ui.m_get_height())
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
        """Return cloned map of node_id -> NodeSettingsModel."""
        try:
            return {node_id: model.m_clone() for node_id, model in self.__m_nodes.items()}
        except Exception:
            return {}
        finally:
            pass

    def m_get_active_nodes(self) -> list[str]:
        """Return ordered list of active canvas node IDs."""
        try:
            return list(self.__m_active_nodes)
        except Exception:
            return []
        finally:
            pass

    def m_get_edges(self) -> list[GraphEdge]:
        """Return list of directed graph edges."""
        try:
            return list(self.__m_edges)
        except Exception:
            return []
        finally:
            pass

    def m_get_node_positions(self) -> dict[str, NodePosition2D]:
        """Return copy of 2D canvas positions keyed by DOM node ID."""
        try:
            return {
                dom_id: NodePosition2D(place.m_get_x(), place.m_get_y())
                for dom_id, place in self.__m_node_positions.items()
            }
        except Exception:
            return {}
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
        """Return cloned UserSettingsDocument with supplied sections replaced."""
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
                    else self.__m_global_settings.m_clone()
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
        except Exception:
            return self.m_clone()
        finally:
            pass

    def m_with_saved_timestamp(self, saved_at_iso: str) -> "UserSettingsDocument":
        """Return a clone stamped with the save time and the version of the app that saves."""
        try:
            return self.m_with_updates(
                saved_at_iso=saved_at_iso, app_version=AppMetadata.VERSION
            )
        except Exception:
            return self.m_clone()
        finally:
            pass

    def m_clone(self) -> "UserSettingsDocument":
        """Return a deep copy of the entire settings document."""
        try:
            return UserSettingsDocument(
                schema_version=self.__m_schema_version,
                app_version=self.__m_app_version,
                saved_at_iso=self.__m_saved_at_iso,
                global_settings=self.__m_global_settings.m_clone(),
                nodes=self.__m_nodes,
                active_nodes=self.__m_active_nodes,
                edges=self.__m_edges,
                node_positions=self.__m_node_positions,
                audition=self.__m_audition,
                ui=self.__m_ui,
                eq_presets=self.__m_eq_presets,
            )
        except Exception as exc:
            raise RuntimeError("Failed to clone UserSettingsDocument") from exc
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
        except Exception:
            return {}
        finally:
            pass

    @staticmethod
    def s_NormalizeActiveNodes(raw_active: list[object]) -> list[str]:
        """Normalize active node IDs and guarantee mandatory input/output endpoints."""
        try:
            return Config_Normalize_Active_Nodes(raw_active)
        except Exception:
            return []
        finally:
            pass

    @staticmethod
    def s_FromDict(
        raw: object,
        strict: bool = False,
    ) -> ServiceResult["UserSettingsDocument"]:
        """Parse settings JSON object (strict for PUT API, lenient per-field for disk load)."""
        try:
            if not isinstance(raw, dict):
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_ROOT,
                    code=StatusCode.INVALID_PARAMETER,
                )

            defaults = DefaultSettingsFactory.s_CreateDefaultDocument()
            raw_ver = raw.get(
                SettingsJsonKeys.SCHEMA_VERSION,
                SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
            )
            version = SettingsSchemaMigrator.s_ParseSchemaVersion(raw_ver)
            parsed_ver = version.m_get_data()
            if version.m_is_err() or parsed_ver is None:
                return ServiceResult.s_Err(version.m_get_message(), code=version.m_get_code())

            app_ver = str(raw.get(SettingsJsonKeys.APP_VERSION, AppMetadata.VERSION))
            saved_iso = str(
                raw.get(SettingsJsonKeys.SAVED_AT_ISO, defaults.m_get_saved_at_iso())
            )

            global_cfg = defaults.m_get_global_settings()
            if SettingsJsonKeys.GLOBAL in raw:
                raw_global = raw[SettingsJsonKeys.GLOBAL]
                if strict:
                    global_result = GlobalSettingsModel.s_FromDict(raw_global)
                    parsed_global = global_result.m_get_data()
                    if global_result.m_is_err() or parsed_global is None:
                        return ServiceResult.s_Err(
                            global_result.m_get_message(), code=StatusCode.INVALID_PARAMETER
                        )
                    global_cfg = parsed_global
                else:
                    global_cfg, _ = GlobalSettingsModel.s_FromDictLenient(raw_global)

            nodes_res = Config_Parse_Nodes_Section(raw, defaults.m_get_nodes(), strict)
            merged_nodes = nodes_res.m_get_data()
            if nodes_res.m_is_err() or merged_nodes is None:
                return ServiceResult.s_Err(
                    nodes_res.m_get_message(), code=StatusCode.INVALID_PARAMETER
                )

            graph_res = Config_Parse_Graph_Section(
                raw,
                defaults.m_get_active_nodes(),
                defaults.m_get_edges(),
                defaults.m_get_audition(),
                strict,
            )
            graph_data = graph_res.m_get_data()
            if graph_res.m_is_err() or graph_data is None:
                return ServiceResult.s_Err(
                    graph_res.m_get_message(), code=StatusCode.INVALID_PARAMETER
                )
            active_nodes, edges, audition = graph_data

            layout_res = Config_Parse_Layout_And_Ui(
                raw, defaults.m_get_node_positions(), defaults.m_get_ui(), strict
            )
            layout_data = layout_res.m_get_data()
            if layout_res.m_is_err() or layout_data is None:
                return ServiceResult.s_Err(
                    layout_res.m_get_message(), code=StatusCode.INVALID_PARAMETER
                )
            merged_positions, ui_cfg = layout_data

            eq_presets = EqPresetSectionReader.s_ReadSaved(raw.get(SettingsJsonKeys.EQ_PRESETS))
            if strict and eq_presets.m_get_problems():
                return ServiceResult.s_Err(
                    "; ".join(eq_presets.m_get_problems()), code=StatusCode.INVALID_PARAMETER
                )

            doc = UserSettingsDocument(
                schema_version=SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
                app_version=app_ver,
                saved_at_iso=saved_iso,
                global_settings=global_cfg,
                nodes=merged_nodes,
                active_nodes=active_nodes,
                edges=edges,
                node_positions=merged_positions,
                audition=audition,
                ui=ui_cfg,
                eq_presets=eq_presets,
            )
            return ServiceResult.s_Ok(doc, SettingsSchemaConstants.MSG_DOCUMENT_PARSED)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{SettingsSchemaConstants.MSG_INVALID_ROOT}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass
