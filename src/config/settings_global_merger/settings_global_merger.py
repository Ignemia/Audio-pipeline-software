"""Merges the global section of an imported settings file onto the current one."""

from src.config.global_settings_model import GlobalSettingsModel
from src.config.import_report_constants.enums import ImportAction
from src.config.import_report_paths import ImportReportPaths
from src.config.import_value_classifier import ImportValueClassifier
from src.config.report_value_formatter import ReportValueFormatter
from src.config.settings_export_constants import SettingsExportConstants
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_value_domain_resolver import SettingsValueDomainResolver
from src.diagnostics import LoggedFailure, RuntimeEventCategory


class SettingsGlobalMerger:
    """Takes over each valid field on its own, so a bad one never costs the others."""

    def __init__(self, domains: SettingsValueDomainResolver) -> None:
        """Bind the accepted values of every setting."""
        try:
            self.__m_domains: SettingsValueDomainResolver = domains
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsGlobalMerger") from exc
        finally:
            pass

    def m_merge(
        self,
        section: object,
        base: GlobalSettingsModel,
        report: SettingsImportReport,
    ) -> GlobalSettingsModel:
        """Apply every in-domain global field onto the current model, one field at a time."""
        try:
            report.m_begin_section()
            merged = base
            if section is None:
                return merged
            fields = report.m_take_object(
                ImportReportPaths.GLOBAL,
                section,
                SettingsImportConstants.MSG_INVALID_GLOBAL_SECTION,
            )
            if fields is None:
                return merged
            for raw_key, raw_value in fields.items():
                key = str(raw_key)
                path = ImportReportPaths.s_Join(ImportReportPaths.GLOBAL, key)
                is_local = key in SettingsExportConstants.LOCAL_GLOBAL_FIELDS
                if is_local or key in SettingsSchemaConstants.REMOVED_GLOBAL_FIELDS:
                    report.m_record(
                        path,
                        ImportAction.SKIPPED,
                        ReportValueFormatter.s_DescribeValue(raw_value),
                        reason=(
                            SettingsImportConstants.MSG_SKIPPED_LOCAL_PARAM
                            if is_local
                            else SettingsImportConstants.MSG_SKIPPED_REMOVED_PARAM
                        ),
                    )
                    continue
                domain = self.__m_domains.m_resolve_global_field(key)
                if domain is None:
                    report.m_reject(path, raw_value, SettingsImportConstants.MSG_UNKNOWN_KEY)
                    continue
                outcome = ImportValueClassifier.s_Preview(domain, raw_value)
                if not outcome.m_is_accepted():
                    ImportValueClassifier.s_Record(outcome, path, raw_value, report)
                    continue
                upd_res = merged.m_with_updates({key: outcome.m_get_value()})
                updated = upd_res.m_get_data()
                if upd_res.m_is_err() or updated is None:
                    report.m_reject(path, raw_value, upd_res.m_get_message())
                    continue
                merged = updated
                ImportValueClassifier.s_Record(outcome, path, raw_value, report)
            return merged
        except Exception as exc:
            report.m_fail_section(
                ImportReportPaths.GLOBAL,
                LoggedFailure.s_Answer(
                    SettingsImportConstants.MSG_SECTION_FAILED, exc, RuntimeEventCategory.SETTINGS
                ).m_get_message(),
            )
            return base
        finally:
            pass
