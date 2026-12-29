"""Turns a settings object of a file or a request into the settings document."""

from src import AppMetadata
from src.common import NodeIdNormalizer
from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.eq_preset_library_model import EqPresetLibraryModel
from src.config.eq_preset_section_reader import EqPresetSectionReader
from src.config.global_settings_model import GlobalSettingsModel
from src.config.graph_edge_parser import GraphEdgeParser
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.parsed_settings import ParsedSettings
from src.config.removed_detector_replacer import RemovedDetectorReplacer
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_schema_migrator import SettingsSchemaMigrator
from src.config.ui_window_settings import UiWindowSettings
from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import NodeConfigMode, NodeIds, ServiceResult, StatusCode
from src.dsp_graph import AuditionMode, AuditionSelection, GraphEdge


class SettingsDocumentReader:
    """Reads section by section; a part that cannot be used keeps its default and is reported."""

    @staticmethod
    def s_Read(raw: object) -> ServiceResult[ParsedSettings]:
        """Upgrade an older object, then parse it; an error means that nothing can be used."""
        try:
            if not isinstance(raw, dict):
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_ROOT, code=StatusCode.INVALID_PARAMETER
                )
            migration = SettingsSchemaMigrator.s_Migrate(raw)
            current = migration.m_get_data()
            if migration.m_is_err() or current is None:
                return migration.m_as_error()
            current, was_replaced = RemovedDetectorReplacer.s_Replace(current)
            return SettingsDocumentReader.s_Parse(
                current,
                upgraded=was_replaced or SettingsSchemaMigrator.s_NeedsMigration(raw),
                notes=(SettingsSchemaConstants.MSG_DETECTOR_REMOVED,) if was_replaced else (),
            )
        except Exception as exc:
            return SettingsDocumentReader.c_Failed(exc)
        finally:
            pass

    @staticmethod
    def s_ReadComplete(raw: object) -> ServiceResult[UserSettingsDocument]:
        """Upgrade and parse an object of which every part must be usable."""
        try:
            reading = SettingsDocumentReader.s_Read(raw)
            parsed = reading.m_get_data()
            if reading.m_is_err() or parsed is None:
                return reading.m_as_error()
            return parsed.m_as_complete()
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass

    @staticmethod
    def s_Parse(
        raw: dict[str, object], upgraded: bool = False, notes: tuple[str, ...] = ()
    ) -> ServiceResult[ParsedSettings]:
        """Parse an object of the current schema version; any other version is an error."""
        try:
            keys = SettingsJsonKeys
            current = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            version = SettingsSchemaMigrator.s_ParseSchemaVersion(
                raw.get(keys.SCHEMA_VERSION, current)
            )
            if version.m_is_err():
                return version.m_as_error()
            if version.m_get_data() != current:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_NOT_UPGRADED, code=StatusCode.INVALID_PARAMETER
                )

            defaults = DefaultSettingsFactory.s_CreateDefaultDocument()
            refused: list[str] = []
            document = defaults.m_with_updates(
                app_version=str(raw.get(keys.APP_VERSION, AppMetadata.VERSION)),
                saved_at_iso=str(raw.get(keys.SAVED_AT_ISO, defaults.m_get_saved_at_iso())),
                global_settings=SettingsDocumentReader.c_ReadGlobal(raw, defaults, refused),
                nodes=SettingsDocumentReader.c_ReadNodes(raw, defaults, refused),
            )
            document = SettingsDocumentReader.c_ReadGraph(raw, document, refused)
            section = raw.get(keys.EQ_PRESETS)
            eq_presets = EqPresetSectionReader.s_ReadSaved(section, can_rename=True)
            document = document.m_with_updates(
                nodes=SettingsDocumentReader.c_DropMissingPreset(
                    document.m_get_nodes(), eq_presets
                ),
                node_positions=SettingsDocumentReader.c_ReadPositions(raw, defaults, refused),
                ui=SettingsDocumentReader.c_ReadUi(raw, defaults, refused),
                eq_presets=eq_presets,
            )
            refused_presets = EqPresetSectionReader.s_ReadSaved(section).m_get_problems()
            return ServiceResult.s_Ok(
                ParsedSettings(document, tuple(refused), refused_presets, upgraded, notes),
                SettingsSchemaConstants.MSG_DOCUMENT_PARSED,
            )
        except Exception as exc:
            return SettingsDocumentReader.c_Failed(exc)
        finally:
            pass

    @staticmethod
    def c_Failed(exc: Exception) -> ServiceResult[ParsedSettings]:
        """Return the error of an unexpected failure, which says nothing about the content."""
        try:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, SettingsSchemaConstants.MSG_DOCUMENT_NOT_READ
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Take(
        raw: dict[str, object], key: str, message: str, refused: list[str]
    ) -> dict[str, object] | None:
        """Return the object under key; None when it is missing, or refused with message."""
        try:
            if key not in raw:
                return None
            section = raw[key]
            if isinstance(section, dict):
                return section
            refused.append(message)
            return None
        except Exception as exc:
            raise RuntimeError(f"Failed to read the section '{key}'") from exc
        finally:
            pass

    @staticmethod
    def c_ReadGlobal(
        raw: dict[str, object], defaults: UserSettingsDocument, refused: list[str]
    ) -> GlobalSettingsModel:
        """Read the global settings field by field."""
        try:
            key = SettingsJsonKeys.GLOBAL
            if key not in raw:
                return defaults.m_get_global_settings()
            settings, problems = GlobalSettingsModel.s_FromDictLenient(raw[key])
            refused.extend(problems)
            return settings
        except Exception as exc:
            raise RuntimeError("Failed to read the global settings") from exc
        finally:
            pass

    @staticmethod
    def c_ReadNodes(
        raw: dict[str, object], defaults: UserSettingsDocument, refused: list[str]
    ) -> dict[str, NodeSettingsModel]:
        """Read every node over its defaults."""
        try:
            nodes = defaults.m_get_nodes()
            section = SettingsDocumentReader.c_Take(
                raw,
                SettingsJsonKeys.NODES,
                SettingsSchemaConstants.MSG_INVALID_NODES_SECTION,
                refused,
            )
            for raw_id, entry in (section or {}).items():
                node_id = NodeIdNormalizer.s_Normalize(raw_id)
                parsed = NodeSettingsModel.s_FromDict(node_id, entry, base=nodes.get(node_id))
                node = parsed.m_get_data()
                if parsed.m_is_err() or node is None:
                    refused.append(parsed.m_get_message())
                    continue
                nodes[node_id] = SettingsDocumentReader.c_FillAdvanced(node, entry)
                refused.extend(NodeSettingsModel.s_FindRefused(node_id, entry))
            return nodes
        except Exception as exc:
            raise RuntimeError("Failed to read the node settings") from exc
        finally:
            pass

    @staticmethod
    def c_DropMissingPreset(
        nodes: dict[str, NodeSettingsModel], presets: EqPresetLibraryModel
    ) -> dict[str, NodeSettingsModel]:
        """Put the equalizer on Custom when the own preset it names was dropped; its curve stays."""
        try:
            equalizer = nodes.get(NodeIds.EQ)
            if equalizer is None or not presets.m_is_missing(equalizer.m_get_active_preset()):
                return nodes
            return {**nodes, NodeIds.EQ: equalizer.m_with_updates(active_preset=None)}
        except Exception as exc:
            raise RuntimeError("Failed to check the preset of the equalizer") from exc
        finally:
            pass

    @staticmethod
    def c_FillAdvanced(node: NodeSettingsModel, entry: object) -> NodeSettingsModel:
        """Give an Advanced node the former defaults for the values its saved entry lacks."""
        try:
            former = SettingsSchemaConstants.LEGACY_ADVANCED_DEFAULTS.get(node.m_get_node_id())
            if former is None or node.m_get_mode() != NodeConfigMode.ADVANCED:
                return node
            saved = entry.get(SettingsJsonKeys.PARAMS) if isinstance(entry, dict) else None
            named = saved if isinstance(saved, dict) else {}
            return node.m_with_updates(
                params={key: value for key, value in former.items() if key not in named}
            )
        except Exception as exc:
            raise RuntimeError("Failed to complete the values of an Advanced node") from exc
        finally:
            pass

    @staticmethod
    def c_ReadGraph(
        raw: dict[str, object], document: UserSettingsDocument, refused: list[str]
    ) -> UserSettingsDocument:
        """Return document with the active nodes, the wires and the monitor choice of raw."""
        try:
            keys, texts = SettingsJsonKeys, SettingsSchemaConstants
            graph = SettingsDocumentReader.c_Take(
                raw, keys.GRAPH, texts.MSG_INVALID_GRAPH_SECTION, refused
            )
            if graph is None:
                return document
            active_nodes: list[str] | None = None
            raw_active = graph.get(keys.ACTIVE_NODES)
            if isinstance(raw_active, list):
                active_nodes = UserSettingsDocument.s_NormalizeActiveNodes(raw_active)
            elif keys.ACTIVE_NODES in graph:
                refused.append(texts.MSG_INVALID_ACTIVE_NODES)
            return document.m_with_updates(
                active_nodes=active_nodes,
                edges=SettingsDocumentReader.c_ReadEdges(graph, refused),
                audition=SettingsDocumentReader.c_ReadAudition(graph, refused),
            )
        except Exception as exc:
            raise RuntimeError("Failed to read the graph") from exc
        finally:
            pass

    @staticmethod
    def c_ReadEdges(graph: dict[str, object], refused: list[str]) -> list[GraphEdge] | None:
        """Read the wires; one bad wire refuses them all, since the rest would not connect."""
        try:
            key = SettingsJsonKeys.EDGES
            if key not in graph:
                return None
            raw_edges = graph[key]
            message = SettingsSchemaConstants.MSG_INVALID_EDGES_LIST
            if not isinstance(raw_edges, list):
                refused.append(message)
                return None
            edges: list[GraphEdge] = []
            for index, item in enumerate(raw_edges):
                parsed = GraphEdgeParser.s_Parse(item) if isinstance(item, dict) else None
                edge = parsed.m_get_data() if parsed is not None else None
                if parsed is None or parsed.m_is_err() or edge is None:
                    reason = message if parsed is None else parsed.m_get_message()
                    refused.append(f"{reason} ({key}[{index}])")
                    return None
                edges.append(edge)
            return edges
        except Exception as exc:
            raise RuntimeError("Failed to read the wires") from exc
        finally:
            pass

    @staticmethod
    def c_ReadAudition(graph: dict[str, object], refused: list[str]) -> AuditionSelection | None:
        """Read what the monitor plays; an unknown mode is reported, the nodes still count."""
        try:
            keys, message = SettingsJsonKeys, SettingsSchemaConstants.MSG_INVALID_AUDITION_SECTION
            section = SettingsDocumentReader.c_Take(graph, keys.AUDITION, message, refused)
            if section is None:
                return None
            raw_mode = section.get(keys.MODE)
            mode = AuditionMode.s_TryFromStr(raw_mode) if raw_mode is not None else None
            if raw_mode is not None and mode is None:
                refused.append(f"{message} ({keys.MODE})")
            selected = section.get(keys.SELECTED_NODE_IDS)
            if not isinstance(selected, list):
                refused.append(f"{message} ({keys.SELECTED_NODE_IDS})")
                return None
            node_ids = [
                NodeIdNormalizer.s_Normalize(str(item)) for item in selected if str(item).strip()
            ]
            return AuditionSelection.s_FromNodeIds(node_ids, explicit_mode=mode)
        except Exception as exc:
            raise RuntimeError("Failed to read the monitor choice") from exc
        finally:
            pass

    @staticmethod
    def c_ReadPositions(
        raw: dict[str, object], defaults: UserSettingsDocument, refused: list[str]
    ) -> dict[str, NodePosition2D]:
        """Read the card places over the default ones."""
        try:
            places = defaults.m_get_node_positions()
            layout = SettingsDocumentReader.c_Take(
                raw,
                SettingsJsonKeys.LAYOUT,
                SettingsSchemaConstants.MSG_INVALID_LAYOUT_SECTION,
                refused,
            )
            saved = SettingsDocumentReader.c_Take(
                layout or {},
                SettingsJsonKeys.NODE_POSITIONS,
                SettingsSchemaConstants.MSG_INVALID_POSITION_MAP,
                refused,
            )
            for raw_id, place in (saved or {}).items():
                dom_id = NodeIdNormalizer.s_ToDomNodeId(raw_id)
                parsed = NodePosition2D.s_FromDict(place)
                position = parsed.m_get_data()
                if parsed.m_is_err() or position is None:
                    refused.append(f"{parsed.m_get_message()} ({raw_id})")
                    continue
                places[dom_id] = position
            return places
        except Exception as exc:
            raise RuntimeError("Failed to read the card places") from exc
        finally:
            pass

    @staticmethod
    def c_ReadUi(
        raw: dict[str, object], defaults: UserSettingsDocument, refused: list[str]
    ) -> UiWindowSettings:
        """Read the window size."""
        try:
            key = SettingsJsonKeys.UI
            if key not in raw:
                return defaults.m_get_ui()
            parsed = UiWindowSettings.s_FromDict(raw[key])
            size = parsed.m_get_data()
            if parsed.m_is_err() or size is None:
                refused.append(parsed.m_get_message())
                return defaults.m_get_ui()
            return size
        except Exception as exc:
            raise RuntimeError("Failed to read the window size") from exc
        finally:
            pass
