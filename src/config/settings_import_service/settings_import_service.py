"""Orchestrates tolerant load, live application, then persistence for one import request."""

from collections.abc import Callable

from src.config.import_report_constants.enums import ImportAction
from src.config.import_report_paths import ImportReportPaths
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport
from src.config.state_store_constants import StateStoreConstants
from src.config.state_store_json_keys import StateStoreJsonKeys
from src.config.tolerant_settings_loader import TolerantSettingsLoader
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult, StatusCode


class SettingsImportService:
    """Orchestrates tolerant load, live application, then persistence for one import request."""

    def __init__(self, loader: TolerantSettingsLoader) -> None:
        """Initialize settings import orchestrator."""
        try:
            self.__m_loader: TolerantSettingsLoader = loader
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsImportService") from exc
        finally:
            pass

    def m_import_payload(
        self,
        payload: dict[str, object],
        current_doc: UserSettingsDocument,
        apply_and_persist: Callable[[UserSettingsDocument], ServiceResult[dict[str, object]]],
    ) -> ServiceResult[dict[str, object]]:
        """Merge a file onto the current document, then apply live and persist via callback."""
        try:
            report = SettingsImportReport()
            load_res = self.__m_loader.m_load(payload, current_doc, report)
            merged = load_res.m_get_data()
            if load_res.m_is_err() or merged is None:
                refused = self.__m_build_data(report, {})
                if load_res.m_get_message() == SettingsImportConstants.MSG_VERSION_FUTURE:
                    refused[SettingsImportConstants.REFUSAL] = (
                        SettingsImportConstants.REFUSAL_NEWER_SCHEMA
                    )
                return load_res.m_as_error(refused)
            taken = (ImportAction.APPLIED, ImportAction.CLAMPED)
            if not any(report.m_get_count(action) for action in taken):
                # Applying the current settings again would only interrupt the voice.
                report.m_add_note(SettingsImportConstants.MSG_IMPORT_EMPTY)
                return ServiceResult.s_Err(
                    SettingsImportConstants.MSG_IMPORT_EMPTY,
                    code=StatusCode.INVALID_PARAMETER,
                    data=self.__m_build_data(report, {}),
                )

            apply_res = apply_and_persist(merged)
            applied = apply_res.m_get_data()
            callback_data = applied if isinstance(applied, dict) else {}
            if apply_res.m_is_err():
                # Live but still an error: only the save failed.
                is_live = callback_data.get(SettingsImportConstants.LIVE_APPLIED) is True
                headline = (
                    SettingsImportConstants.MSG_PERSIST_FAILED
                    if is_live
                    else SettingsImportConstants.MSG_LIVE_REJECTED
                )
                reason = apply_res.m_get_message()
                if reason.startswith(StateStoreConstants.MSG_RUNTIME_NOT_APPLIED):
                    # That text speaks of a save, which an import has not made at this point.
                    reason = self.__m_describe_hydration(callback_data)
                report.m_record(
                    (
                        ImportReportPaths.PERSIST
                        if is_live
                        else ImportReportPaths.LIVE
                    ),
                    ImportAction.REJECTED,
                    None,
                    None,
                    reason,
                )
                return ServiceResult.s_Err(
                    headline,
                    code=apply_res.m_get_code(),
                    data=self.__m_build_data(report, callback_data),
                )
            for warning in self.__m_list_warnings(callback_data):
                report.m_add_note(warning)
            return ServiceResult.s_Ok(
                self.__m_build_data(report, callback_data),
                SettingsImportConstants.MSG_IMPORT_OK,
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{SettingsImportConstants.MSG_LIVE_REJECTED}: {exc}",
                code=StatusCode.ERROR,
            )
        finally:
            pass

    def __m_describe_hydration(self, callback_data: dict[str, object]) -> str:
        """Return the warnings of the refused live apply, or a general reason without any."""
        try:
            warnings = self.__m_list_warnings(callback_data)
            return "; ".join(warnings) or SettingsImportConstants.MSG_LIVE_FAILED
        except Exception:
            return SettingsImportConstants.MSG_LIVE_FAILED
        finally:
            pass

    def __m_list_warnings(self, callback_data: dict[str, object]) -> list[str]:
        """Return what the live audio took over differently from the file."""
        try:
            hydration = callback_data.get(SettingsImportConstants.HYDRATION)
            if not isinstance(hydration, dict):
                return []
            warnings = hydration.get(StateStoreJsonKeys.WARNINGS)
            return [str(line) for line in warnings] if isinstance(warnings, list) else []
        except Exception as exc:
            raise ValueError("Failed to read the warnings of the live audio") from exc
        finally:
            pass

    def __m_build_data(
        self, report: SettingsImportReport, callback_data: dict[str, object]
    ) -> dict[str, object]:
        """Assemble the response payload: both flags False, the callback's data, the report."""
        try:
            return {
                SettingsImportConstants.LIVE_APPLIED: False,
                SettingsImportConstants.PERSISTED: False,
                **callback_data,
                SettingsImportConstants.REPORT: report.m_to_dict(),
            }
        except Exception:
            return {SettingsImportConstants.REPORT: report.m_to_dict()}
        finally:
            pass
