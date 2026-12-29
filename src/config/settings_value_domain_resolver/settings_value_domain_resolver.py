"""Maps a settings path to the value space already owned by a node or model."""

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.i_import_field_domain import IImportFieldDomain
from src.config.import_field_domain import ImportFieldDomain
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_value_domain_constants import SettingsValueDomainConstants


class SettingsValueDomainResolver:
    """Maps a settings path to the value space already owned by a node or model."""

    def m_resolve_node_field(self, node_id: str, key: str) -> IImportFieldDomain | None:
        """Return the domain for one node parameter, deriving it for passthrough stubs."""
        try:
            owned = SettingsValueDomainConstants.OWNED_NODE_FIELDS.get(node_id)
            if owned is not None:
                domain = owned.get(key)
                if domain is not None:
                    return domain
            return self.__m_derive_from_default(node_id, key)
        except Exception:
            return None
        finally:
            pass

    def __m_derive_from_default(self, node_id: str, key: str) -> IImportFieldDomain | None:
        """Fall back to the factory default value's type when no node publishes the bound."""
        try:
            defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS.get(node_id)
            if not isinstance(defaults, dict) or key not in defaults:
                return None
            return ImportFieldDomain.s_FromDefaultValue(defaults[key])
        except Exception:
            return None
        finally:
            pass

    def m_resolve_global_field(self, key: str) -> IImportFieldDomain | None:
        """Return the domain for one global settings field (legacy aliases included)."""
        try:
            return SettingsValueDomainConstants.GLOBAL_FIELDS.get(key)
        except Exception:
            return None
        finally:
            pass

    def m_resolve_node_control(self, key: str) -> IImportFieldDomain | None:
        """Return the domain for a node-level control key (enabled, bypassed, mode, preset)."""
        try:
            return SettingsValueDomainConstants.NODE_CONTROL_FIELDS.get(key)
        except Exception:
            return None
        finally:
            pass

    def m_resolve_position_field(self, key: str) -> IImportFieldDomain | None:
        """Return the canvas coordinate domain for an 'x' or 'y' key."""
        try:
            if key in (SettingsJsonKeys.X, SettingsJsonKeys.Y):
                return SettingsValueDomainConstants.NODE_POSITION_DOMAIN
            return None
        except Exception:
            return None
        finally:
            pass

    def m_get_covered_node_keys(self) -> frozenset[str]:
        """Return every 'node_id.param' key the resolver can classify (drift-guard surface)."""
        try:
            covered: set[str] = set()
            for node_id, params in DefaultSettingsFactory.DEFAULT_NODE_PARAMS.items():
                for key in params:
                    if self.m_resolve_node_field(node_id, key) is not None:
                        covered.add(f"{node_id}.{key}")
            return frozenset(covered)
        except Exception:
            return frozenset()
        finally:
            pass

    def m_get_owned_node_ids(self) -> frozenset[str]:
        """Return node ids whose bounds are published by their own constants package."""
        try:
            return frozenset(SettingsValueDomainConstants.OWNED_NODE_FIELDS.keys())
        except Exception:
            return frozenset()
        finally:
            pass

