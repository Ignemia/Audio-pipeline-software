"""Asks the node registry what a node says about its parameters."""

from typing import ClassVar

from src.dsp_core import INodeParameterRules, NodeRegistry, ServiceResult, StatusCode
from src.dsp_nodes.default_node_catalog import DefaultNodeCatalog


class SettingsNodeRules:
    """The only way for the settings to a node's defaults and to its check of a value set."""

    __m_registry: ClassVar[NodeRegistry | None] = None

    @classmethod
    def c_GetRules(cls, node_id: str) -> INodeParameterRules:
        """Return the rules of a node; asking for one that registered none is a mistake."""
        try:
            registry = cls.__m_registry
            if registry is None:
                registry = NodeRegistry()
                registered = DefaultNodeCatalog.s_RegisterAll(registry)
                if registered.m_is_err():
                    raise RuntimeError(registered.m_get_message())
                cls.__m_registry = registry
            rules = registry.m_get_parameter_rules(node_id)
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
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
