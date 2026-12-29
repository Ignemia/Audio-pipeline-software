"""Stores what PUT /api/layout sends: node places, visible nodes and the window size."""

from typing import ClassVar

from src.api.controller_constants import ControllerConstants
from src.config import (
    ISettingsDocumentStore,
    SettingsAnswerBuilder,
    SettingsDocumentEditor,
    SettingsJsonKeys,
    SettingsSaving,
)
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class SettingsLayoutUpdater:
    """Changes the canvas layout only; audio settings are never touched."""

    # What a request may change: the JSON type of each field and the text when it is another.
    FIELDS: ClassVar[dict[str, tuple[type, str]]] = {
        SettingsJsonKeys.NODE_POSITIONS: (dict, ControllerConstants.MSG_INVALID_POSITIONS),
        SettingsJsonKeys.ACTIVE_NODES: (list, ControllerConstants.MSG_INVALID_ACTIVE_NODES),
        SettingsJsonKeys.UI: (dict, ControllerConstants.MSG_INVALID_UI_OBJ),
    }

    def __init__(self, state_store: ISettingsDocumentStore) -> None:
        """Bind the store that keeps the layout."""
        try:
            self.__m_state_store: ISettingsDocumentStore = state_store
        except Exception as exc:
            raise RuntimeError("Failed to initialize SettingsLayoutUpdater") from exc
        finally:
            pass

    def m_update_layout(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Change the given fields; when one is refused, none of them changes."""
        try:
            fields = [name for name in self.FIELDS if name in payload]
            if not fields:
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_LAYOUT_EMPTY,
                    code=StatusCode.INVALID_PARAMETER,
                )
            for name in fields:
                wanted_type, message = self.FIELDS[name]
                if not isinstance(payload[name], wanted_type):
                    return ServiceResult.s_Err(message, code=StatusCode.INVALID_PARAMETER)
            raw_places = payload.get(SettingsJsonKeys.NODE_POSITIONS)
            raw_nodes = payload.get(SettingsJsonKeys.ACTIVE_NODES)
            raw_ui = payload.get(SettingsJsonKeys.UI)
            stored = self.__m_state_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeLayout(
                    document,
                    positions=raw_places if isinstance(raw_places, dict) else None,
                    active_nodes=(
                        [str(node_id) for node_id in raw_nodes]
                        if isinstance(raw_nodes, list)
                        else None
                    ),
                    ui=raw_ui if isinstance(raw_ui, dict) else None,
                ),
                SettingsSaving.SOON,
            )
            document = stored.m_get_data()
            if stored.m_is_err() or document is None:
                return stored.m_as_error()
            now: dict[str, object] = {
                SettingsJsonKeys.NODE_POSITIONS: {
                    dom_id: place.m_to_dict()
                    for dom_id, place in document.m_get_node_positions().items()
                },
                SettingsJsonKeys.ACTIVE_NODES: document.m_get_active_nodes(),
                SettingsJsonKeys.UI: document.m_get_ui().m_to_dict(),
            }
            return ServiceResult.s_Ok(
                SettingsAnswerBuilder.s_WithStatus(
                    self.__m_state_store, {name: now[name] for name in fields}
                ),
                ControllerConstants.MSG_LAYOUT_UPDATED,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass
