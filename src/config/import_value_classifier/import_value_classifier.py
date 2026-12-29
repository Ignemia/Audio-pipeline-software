"""Decides whether one value of an imported settings file is taken, corrected or refused."""

from src.config.i_import_field_domain import IImportFieldDomain
from src.config.import_classification import ImportClassification
from src.config.import_report_constants.enums import ImportAction
from src.config.report_value_formatter import ReportValueFormatter
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport


class ImportValueClassifier:
    """The same answer and the same report line for a value of any section."""

    @staticmethod
    def s_ClassifyAndRecord(
        domain: IImportFieldDomain,
        raw: object,
        path: str,
        report: SettingsImportReport,
        refusal: str = "",
    ) -> ImportClassification:
        """Decide one field's disposition and record exactly one report entry for it.

        A refusal is the reason to reject the value even when it is valid by itself.
        """
        try:
            outcome = ImportValueClassifier.s_Preview(domain, raw)
            if refusal and outcome.m_is_accepted():
                outcome = ImportClassification(False, None, ImportAction.REJECTED, refusal)
            ImportValueClassifier.s_Record(outcome, path, raw, report)
            return outcome
        except Exception as exc:
            return ImportClassification(False, None, ImportAction.REJECTED, str(exc))
        finally:
            pass

    @staticmethod
    def s_Preview(
        domain: IImportFieldDomain,
        raw: object,
    ) -> ImportClassification:
        """Decide one value's disposition, including its report wording, without recording it."""
        try:
            if raw is None:
                if domain.m_allows_null():
                    return ImportClassification(
                        True,
                        None,
                        ImportAction.APPLIED,
                        SettingsImportConstants.MSG_APPLIED,
                    )
                return ImportClassification(
                    False,
                    None,
                    ImportAction.REJECTED,
                    SettingsImportConstants.MSG_NULL_REJECTED,
                )
            parsed = domain.m_parse(raw)
            if parsed is None:
                reason = (
                    SettingsImportConstants.MSG_ENUM_REJECTED.format(
                        bounds=domain.m_describe_bounds()
                    )
                    if domain.m_is_enumerated()
                    else SettingsImportConstants.MSG_BAD_TYPE.format(
                        expected=domain.m_describe_expected_type()
                    )
                )
                return ImportClassification(False, None, ImportAction.REJECTED, reason)
            if domain.m_is_numeric() and not domain.m_is_in_domain(parsed):
                clamped = domain.m_clamp(parsed)
                return ImportClassification(
                    True,
                    clamped,
                    ImportAction.CLAMPED,
                    SettingsImportConstants.MSG_CLAMPED.format(
                        bounds=domain.m_describe_bounds(),
                        direction=ReportValueFormatter.s_DescribeDirection(parsed, clamped),
                    ),
                )
            coerced = isinstance(raw, str) and not isinstance(parsed, str)
            return ImportClassification(
                True,
                parsed,
                ImportAction.CLAMPED if coerced else ImportAction.APPLIED,
                (
                    SettingsImportConstants.MSG_COERCED
                    if coerced
                    else SettingsImportConstants.MSG_APPLIED
                ),
            )
        except Exception as exc:
            return ImportClassification(False, None, ImportAction.REJECTED, str(exc))
        finally:
            pass

    @staticmethod
    def s_Record(
        outcome: ImportClassification,
        path: str,
        raw: object,
        report: SettingsImportReport,
    ) -> bool:
        """Write the report entry describing how one raw value was handled."""
        try:
            report.m_record(
                path,
                outcome.m_get_action(),
                ReportValueFormatter.s_DescribeValue(raw),
                (
                    ReportValueFormatter.s_DescribeValue(outcome.m_get_value())
                    if outcome.m_is_accepted()
                    else None
                ),
                outcome.m_get_reason(),
            )
            return True
        except Exception:
            return False
        finally:
            pass
