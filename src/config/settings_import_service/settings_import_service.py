"""Orchestrates tolerant load, live application, then persistence for one import request."""

from collections.abc import Callable

from src.config.import_report_constants.enums import ImportAction
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport
from src.config.tolerant_settings_loader import TolerantSettingsLoader
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult, StatusCode


class SettingsImportService:
    """Orchestrates tolerant load, live application, then persistence for one import request."""

    def __init__(self, loader: TolerantSettingsLoader | None = None) -> None:
        """Initialize settings import orchestrator."""
        try:
            self.__m_loader: TolerantSettingsLoader = (
                loader if loader is not None else TolerantSettingsLoader()
            )
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsImportService") from exc
        finally:
            pass

    def m_get_loader(self) -> TolerantSettingsLoader:
        """Return the injected tolerant loader."""
        try:
            return self.__m_loader
        except Exception as exc:
            raise RuntimeError("Failed to access tolerant loader") from exc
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
                refused = self.__m_build_data(report, {}, apply_res=None)
                if load_res.m_get_message() == SettingsImportConstants.MSG_VERSION_FUTURE:
                    refused[SettingsImportConstants.REFUSAL] = (
                        SettingsImportConstants.REFUSAL_NEWER_SCHEMA
                    )
                return ServiceResult.s_Err(
                    load_res.m_get_message(),
                    code=load_res.m_get_code(),
                    data=refused,
                )
            if report.m_is_empty():
                report.m_add_note(SettingsImportConstants.MSG_IMPORT_EMPTY)

            apply_res = apply_and_persist(merged)
            applied = apply_res.m_get_data()
            callback_data = applied if isinstance(applied, dict) else {}
            if apply_res.m_is_err():
                persisted = bool(callback_data.get(SettingsImportConstants.PERSISTED, False))
                headline = (
                    SettingsImportConstants.MSG_PERSIST_FAILED
                    if persisted
                    else SettingsImportConstants.MSG_LIVE_REJECTED
                )
                report.m_record(
                    (
                        SettingsImportConstants.PATH_PERSIST
                        if persisted
                        else SettingsImportConstants.PATH_LIVE
                    ),
                    ImportAction.REJECTED,
                    None,
                    None,
                    headline if persisted else apply_res.m_get_message(),
                )
                return ServiceResult.s_Err(
                    headline,
                    code=apply_res.m_get_code(),
                    data=self.__m_build_data(report, callback_data, apply_res),
                )
            return ServiceResult.s_Ok(
                self.__m_build_data(report, callback_data, apply_res),
                SettingsImportConstants.MSG_IMPORT_OK,
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{SettingsImportConstants.MSG_LIVE_REJECTED}: {exc}",
                code=StatusCode.ERROR,
            )
        finally:
            pass

    def __m_build_data(
        self,
        report: SettingsImportReport,
        callback_data: dict[str, object],
        apply_res: ServiceResult[dict[str, object]] | None,
    ) -> dict[str, object]:
        """Assemble the response payload: report first, then whatever the caller returned."""
        try:
            succeeded = apply_res is not None and apply_res.m_is_ok()
            data: dict[str, object] = {
                SettingsImportConstants.REPORT: report.m_to_dict(),
                SettingsImportConstants.LIVE_APPLIED: bool(
                    callback_data.get(SettingsImportConstants.LIVE_APPLIED, succeeded)
                ),
                SettingsImportConstants.PERSISTED: bool(
                    callback_data.get(SettingsImportConstants.PERSISTED, False)
                ),
            }
            data.update(callback_data)
            data[SettingsImportConstants.REPORT] = report.m_to_dict()
            return data
        except Exception:
            return {SettingsImportConstants.REPORT: report.m_to_dict()}
        finally:
            pass

