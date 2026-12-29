"""Asks the node registry what a node says about its parameters."""

from typing import ClassVar

from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import INodeParameterRules, NodeRegistry, ServiceResult
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog


class SettingsNodeRules:
    """The only way for the settings to what a node says about its parameters."""

    __m_registry: ClassVar[NodeRegistry | None] = None

    @classmethod
    def c_FindRules(cls, node_id: str) -> INodeParameterRules | None:
        """Return the rules of a node, or None when it registered none."""
        try:
            registry = cls.__m_registry
            if registry is None:
                registry = NodeRegistry()
                registered = DefaultNodeCatalog.s_RegisterAll(registry)
                if registered.m_is_err():
                    raise RuntimeError(registered.m_get_message())
                cls.__m_registry = registry
            return registry.m_get_parameter_rules(node_id)
        except Exception as exc:
            raise RuntimeError(f"Failed to look up the rules of node '{node_id}'") from exc
        finally:
            pass

    @staticmethod
    def c_GetRules(node_id: str) -> INodeParameterRules:
        """Return the rules of a node; asking for one that registered none is a mistake."""
        try:
            rules = SettingsNodeRules.c_FindRules(node_id)
            if rules is None:
                raise KeyError(node_id)
            return rules
        except Exception as exc:
            raise RuntimeError(f"No parameter rules for node '{node_id}'") from exc
        finally:
            pass

    @staticmethod
    def s_GetDefaults(node_id: str) -> dict[str, object]:
        """Return a new copy of the default parameters of a node."""
        try:
            return SettingsNodeRules.c_GetRules(node_id).m_get_defaults()
        except Exception as exc:
            raise RuntimeError(f"No default parameters for node '{node_id}'") from exc
        finally:
            pass

    @staticmethod
    def s_CheckTogether(node_id: str, params: dict[str, object]) -> ServiceResult[bool]:
        """Ask the node whether these values fit together."""
        try:
            return SettingsNodeRules.c_GetRules(node_id).m_check_together(params)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS, data=False)
        finally:
            pass

    @staticmethod
    def s_GetChosenValues(node_id: str, params: dict[str, object]) -> dict[str, object]:
        """Return the values that the choices in params bring along; a node may have none."""
        try:
            rules = SettingsNodeRules.c_FindRules(node_id)
            return {} if rules is None else rules.m_get_chosen_values(params)
        except Exception as exc:
            raise RuntimeError(f"No values of the choices for node '{node_id}'") from exc
        finally:
            pass
