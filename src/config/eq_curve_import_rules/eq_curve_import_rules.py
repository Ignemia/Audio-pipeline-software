"""Which equalizer curve and preset name a settings import may take over."""

from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.config.import_value_classifier import ImportValueClassifier
from src.config.node_settings_model import NodeSettingsModel
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_node_rules import SettingsNodeRules
from src.config.settings_value_domain_resolver import SettingsValueDomainResolver
from src.dsp_core import NodeIds


class EqCurveImportRules:
    """Keeps an imported equalizer curve and the name of its preset together."""

    def __init__(self, domains: SettingsValueDomainResolver) -> None:
        """Keep the resolver that knows the legal values of every parameter."""
        try:
            self.__m_domains: SettingsValueDomainResolver = domains
        except Exception as exc:
            raise ValueError("Failed to initialize EqCurveImportRules") from exc
        finally:
            pass

    @staticmethod
    def c_RefuseCurve() -> dict[str, str]:
        """Return the refusal of every part of an equalizer curve."""
        try:
            return dict.fromkeys(
                SettingsImportConstants.EQ_CURVE_FIELDS,
                SettingsImportConstants.MSG_EQ_CURVE_REFUSED,
            )
        except Exception:
            raise
        finally:
            pass

    def m_find_refusals(
        self, node_id: str, entry: dict[str, object], current: NodeSettingsModel
    ) -> dict[str, str]:
        """Return the reason per key that is refused although its value alone may be valid.

        An equalizer curve is taken over as a whole: when a part is wrong or the parts do not
        fit together (counting the current values the file leaves out), all of it is refused.
        The name of another preset is refused when the file brings no curve for it.
        """
        try:
            raw_params = entry.get(SettingsJsonKeys.PARAMS)
            if node_id != NodeIds.EQ:
                return {}
            if raw_params is None:
                raw_params = {}
            if not isinstance(raw_params, dict):
                return self.c_RefuseCurve()
            curve: dict[str, object] = {}
            for key in EqPresetLibraryConstants.CURVE_KEYS:
                if key not in raw_params:
                    continue
                domain = self.__m_domains.m_resolve_node_field(node_id, key)
                if domain is None:
                    return self.c_RefuseCurve()
                outcome = ImportValueClassifier.s_Preview(domain, raw_params[key])
                if not outcome.m_is_accepted():
                    return self.c_RefuseCurve()
                curve[key] = outcome.m_get_value()
            if not curve:
                name = entry.get(SettingsJsonKeys.ACTIVE_PRESET)
                if name is None or name == current.m_get_active_preset():
                    return {}
                return {
                    SettingsJsonKeys.ACTIVE_PRESET: (
                        SettingsImportConstants.MSG_EQ_PRESET_WITHOUT_CURVE
                    )
                }
            together = {**current.m_get_params(), **curve}
            fits = SettingsNodeRules.s_CheckTogether(node_id, together).m_is_ok()
            return {} if fits else self.c_RefuseCurve()
        except Exception:
            return self.c_RefuseCurve()
        finally:
            pass

    def m_is_preset_outdated(
        self, node_id: str, cleaned: dict[str, object], current: NodeSettingsModel
    ) -> bool:
        """Whether the accepted values change the equalizer curve without naming its preset."""
        try:
            params = cleaned.get(SettingsJsonKeys.PARAMS)
            if node_id != NodeIds.EQ or not isinstance(params, dict):
                return False
            if SettingsJsonKeys.ACTIVE_PRESET in cleaned:
                return False
            current_params = current.m_get_params()
            return any(
                key in params and params[key] != current_params.get(key)
                for key in EqPresetLibraryConstants.CURVE_KEYS
            )
        except Exception:
            return True
        finally:
            pass
