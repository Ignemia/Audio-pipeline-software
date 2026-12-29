"""Upgrades older settings dictionaries to CURRENT_SCHEMA_VERSION sequentially."""

from copy import deepcopy

from src.config.canvas_layout_upgrader import CanvasLayoutUpgrader
from src.config.i_settings_upgrade_step import ISettingsUpgradeStep
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_upgrade_v0 import SettingsUpgradeV0
from src.config.settings_upgrade_v1 import SettingsUpgradeV1
from src.config.settings_upgrade_v2 import SettingsUpgradeV2
from src.config.settings_upgrade_v3 import SettingsUpgradeV3
from src.config.settings_upgrade_v4 import SettingsUpgradeV4
from src.config.settings_upgrade_v5 import SettingsUpgradeV5
from src.config.settings_upgrade_v6 import SettingsUpgradeV6
from src.config.settings_upgrade_v7 import SettingsUpgradeV7
from src.config.settings_upgrade_v9 import SettingsUpgradeV9
from src.config.settings_upgrade_v10 import SettingsUpgradeV10
from src.config.settings_upgrade_v11 import SettingsUpgradeV11
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class SettingsSchemaMigrator:
    """Upgrades older settings dictionaries to CURRENT_SCHEMA_VERSION sequentially."""

    @staticmethod
    def s_NeedsMigration(raw: dict[str, object]) -> bool:
        """Return True if raw payload has a schema_version older than current."""
        try:
            parsed = NumericClampHelper.s_ParseInt(
                raw.get(SettingsJsonKeys.SCHEMA_VERSION, SettingsSchemaConstants.SCHEMA_V0)
            )
            if parsed is None:
                return False
            return (
                SettingsSchemaConstants.MIN_SCHEMA_VERSION
                <= parsed
                < SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_ParseSchemaVersion(raw_ver: object) -> ServiceResult[int]:
        """Return the version number; an unreadable, too old or future one is refused."""
        try:
            parsed = NumericClampHelper.s_ParseInt(raw_ver)
            if parsed is None or parsed < SettingsSchemaConstants.MIN_SCHEMA_VERSION:
                message = SettingsSchemaConstants.MSG_INVALID_SCHEMA_VERSION
            elif parsed > SettingsSchemaConstants.CURRENT_SCHEMA_VERSION:
                message = SettingsSchemaConstants.MSG_FUTURE_SCHEMA_VERSION
            else:
                return ServiceResult.s_Ok(parsed)
            return ServiceResult.s_Err(message, code=StatusCode.INVALID_PARAMETER)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, code=StatusCode.INVALID_PARAMETER
            )
        finally:
            pass

    @staticmethod
    def s_UpgradeSteps() -> tuple[type[ISettingsUpgradeStep], ...]:
        """Return the upgrade steps; the one at place n leads from version n to n + 1."""
        try:
            return (
                SettingsUpgradeV0,
                SettingsUpgradeV1,
                SettingsUpgradeV2,
                SettingsUpgradeV3,
                SettingsUpgradeV4,
                SettingsUpgradeV5,
                SettingsUpgradeV6,
                SettingsUpgradeV7,
                CanvasLayoutUpgrader,
                SettingsUpgradeV9,
                SettingsUpgradeV10,
                SettingsUpgradeV11,
            )
        except Exception as exc:
            raise RuntimeError("Failed to list the upgrade steps") from exc
        finally:
            pass

    @staticmethod
    def c_Run(step: type[ISettingsUpgradeStep], document: dict[str, object]) -> bool:
        """Return False when the step broke off; the document is then of no use."""
        try:
            return step.s_Upgrade(document)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Migrate(raw: dict[str, object]) -> ServiceResult[dict[str, object]]:
        """Upgrade legacy schema payloads sequentially or reject invalid/future versions."""
        try:
            if not isinstance(raw, dict):
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_ROOT,
                    code=StatusCode.INVALID_PARAMETER,
                )

            raw_ver = raw.get(SettingsJsonKeys.SCHEMA_VERSION, SettingsSchemaConstants.SCHEMA_V0)
            version = SettingsSchemaMigrator.s_ParseSchemaVersion(raw_ver)
            parsed_ver = version.m_get_data()
            if version.m_is_err() or parsed_ver is None:
                return version.m_as_error()

            upgraded = deepcopy(raw)
            for step in SettingsSchemaMigrator.s_UpgradeSteps()[parsed_ver:]:
                if not SettingsSchemaMigrator.c_Run(step, upgraded):
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_MIGRATION_FAILED, code=StatusCode.ERROR
                    )
            upgraded[SettingsJsonKeys.SCHEMA_VERSION] = (
                SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )

            return ServiceResult.s_Ok(upgraded, SettingsSchemaConstants.MSG_MIGRATED_OK)
        except RecursionError as exc:
            return LoggedFailure.s_Answer(
                SettingsSchemaConstants.MSG_INVALID_ROOT,
                exc,
                RuntimeEventCategory.SETTINGS,
                code=StatusCode.INVALID_PARAMETER,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, SettingsSchemaConstants.MSG_MIGRATION_FAILED
            )
        finally:
            pass
