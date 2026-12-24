"""Stores what PUT /api/layout sends: node places, visible nodes and the window size."""

from src.api.api_response_keys import ApiResponseKeys
from src.api.controller_constants import ControllerConstants
from src.api.settings_layout_updater.utils import Api_Apply_Ui_Layout_Update
from src.config import PipelineStateStoreService, SettingsJsonKeys
from src.dsp_core import ServiceResult, StatusCode


class SettingsLayoutUpdater:
    """Changes the canvas layout only; audio settings are never touched."""

    def __init__(self, state_store: PipelineStateStoreService) -> None:
        """Bind the store that keeps the layout."""
        try:
            self.__m_state_store: PipelineStateStoreService = state_store
        except Exception as exc:
            raise RuntimeError("Failed to initialize SettingsLayoutUpdater") from exc
        finally:
            pass

    def m_update_layout(
        self,
        _params: dict[str, str],
        payload: dict[str, object],
    ) -> ServiceResult[dict[str, object]]:
        """Update 2D node positions, active node set, and/or UI window bounds."""
        try:
            updated_fields: dict[str, object] = {}

            if SettingsJsonKeys.NODE_POSITIONS in payload:
                raw_pos = payload[SettingsJsonKeys.NODE_POSITIONS]
                if not isinstance(raw_pos, dict):
                    return ServiceResult.s_Err(
                        ControllerConstants.MSG_INVALID_POSITIONS,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                pos_res = self.__m_state_store.m_update_node_positions(raw_pos)
                if pos_res.m_is_err():
                    return ServiceResult.s_Err(
                        pos_res.m_get_message(), code=pos_res.m_get_code()
                    )
                updated_fields[SettingsJsonKeys.NODE_POSITIONS] = pos_res.m_get_data()

            if SettingsJsonKeys.ACTIVE_NODES in payload:
                raw_active = payload[SettingsJsonKeys.ACTIVE_NODES]
                if not isinstance(raw_active, list):
                    return ServiceResult.s_Err(
                        ControllerConstants.MSG_INVALID_ACTIVE_NODES,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                act_res = self.__m_state_store.m_update_active_nodes(
                    [str(nid) for nid in raw_active]
                )
                if act_res.m_is_err():
                    return ServiceResult.s_Err(
                        act_res.m_get_message(), code=act_res.m_get_code()
                    )
                updated_fields[SettingsJsonKeys.ACTIVE_NODES] = act_res.m_get_data()

            if SettingsJsonKeys.UI in payload:
                ui_res = Api_Apply_Ui_Layout_Update(
                    self.__m_state_store, payload[SettingsJsonKeys.UI]
                )
                if ui_res.m_is_err():
                    return ui_res
                updated_fields[SettingsJsonKeys.UI] = ui_res.m_get_data()

            if not updated_fields:
                return ServiceResult.s_Err(
                    ControllerConstants.MSG_LAYOUT_EMPTY,
                    code=StatusCode.INVALID_PARAMETER,
                )

            updated_fields[ApiResponseKeys.SETTINGS_STATUS] = (
                self.__m_state_store.m_get_sync_status().m_to_dict()
            )
            return ServiceResult.s_Ok(updated_fields, ControllerConstants.MSG_LAYOUT_UPDATED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Layout update failed: {exc}")
        finally:
            pass
