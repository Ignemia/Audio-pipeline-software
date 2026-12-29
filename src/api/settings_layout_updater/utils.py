"""Helper functions for SettingsLayoutUpdater."""

from src.api.controller_constants import ControllerConstants
from src.config import PipelineStateStoreService
from src.dsp_core import ServiceResult, StatusCode


def Api_Apply_Ui_Layout_Update(
    state_store: PipelineStateStoreService,
    raw_ui: object,
) -> ServiceResult[dict[str, object]]:
    """Parse and persist window width/height layout bounds from PUT /api/layout."""
    try:
        if not isinstance(raw_ui, dict):
            return ServiceResult.s_Err(
                ControllerConstants.MSG_INVALID_UI_OBJ,
                code=StatusCode.INVALID_PARAMETER,
            )
        cur_ui = state_store.m_get_document_snapshot().m_get_ui()
        patched = cur_ui.m_with_updates(raw_ui)
        next_ui = patched.m_get_data()
        if patched.m_is_err() or next_ui is None:
            return ServiceResult.s_Err(patched.m_get_message(), code=patched.m_get_code())

        ui_res = state_store.m_update_ui_window(
            width=next_ui.m_get_width(), height=next_ui.m_get_height()
        )
        ui_obj = ui_res.m_get_data()
        if ui_obj is None:
            return ServiceResult.s_Err(ui_res.m_get_message(), code=ui_res.m_get_code())
        ui_dict: dict[str, object] = dict(ui_obj.m_to_dict())
        return ServiceResult.s_Ok(ui_dict)
    except Exception as exc:
        return ServiceResult.s_Err(
            f"UI layout update failed: {exc}",
            code=StatusCode.INVALID_PARAMETER,
        )
    finally:
        pass
