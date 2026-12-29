"""Checks a whole settings document against the nodes the app has."""

from src.config.runtime_environment_policy import RuntimeEnvironmentPolicy
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService


class SettingsGraphChecker:
    """Refuses settings whose wiring, heard nodes or node values the live graph cannot take."""

    def __init__(
        self, graph: AudioGraphService | None, env_policy: RuntimeEnvironmentPolicy
    ) -> None:
        """Bind the live graph (None: nothing is checked) and what this app may use."""
        try:
            self.__m_graph: AudioGraphService | None = graph
            self.__m_env_policy: RuntimeEnvironmentPolicy = env_policy
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Refuse(message: str) -> ServiceResult[bool]:
        """Return the refusal of a document."""
        try:
            return ServiceResult.s_Err(message, code=StatusCode.INVALID_PARAMETER, data=False)
        except Exception:
            raise
        finally:
            pass

    def m_check(self, document: UserSettingsDocument) -> ServiceResult[bool]:
        """Return an error with the first problem of the document."""
        try:
            if self.__m_graph is None:
                return ServiceResult.s_Ok(True)
            for check in (
                self.__m_check_wiring,
                self.__m_check_heard_nodes,
                self.__m_check_parameters,
                self.__m_check_environment,
            ):
                checked = check(self.__m_graph, document)
                if checked.m_is_err():
                    return checked
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return self.c_Refuse(f"Document validation failed: {exc}")
        finally:
            pass

    def __m_check_wiring(
        self, graph: AudioGraphService, document: UserSettingsDocument
    ) -> ServiceResult[bool]:
        """Every wire must join two known nodes, without a loop."""
        try:
            edges = document.m_get_edges()
            for edge in edges:
                src = edge.m_get_source_id()
                dst = edge.m_get_target_id()
                if src == dst:
                    return self.c_Refuse(f"{SettingsSchemaConstants.MSG_SELF_LOOP}: '{src}'")
                if graph.m_get_node(src).m_is_err() or graph.m_get_node(dst).m_is_err():
                    return self.c_Refuse(f"Unknown node in settings edge '{src}' -> '{dst}'")
            if graph.m_has_cycle(edges):
                return self.c_Refuse(SettingsSchemaConstants.MSG_GRAPH_CYCLE)
            problem = graph.m_find_wiring_problem(edges)
            return self.c_Refuse(problem) if problem else ServiceResult.s_Ok(True)
        except Exception:
            raise
        finally:
            pass

    def __m_check_heard_nodes(
        self, graph: AudioGraphService, document: UserSettingsDocument
    ) -> ServiceResult[bool]:
        """The nodes chosen for listening must exist."""
        try:
            for node_id in document.m_get_audition().m_get_selected_ids():
                if graph.m_get_node(node_id).m_is_err():
                    return self.c_Refuse(f"Unknown node '{node_id}' in audition selection")
            return ServiceResult.s_Ok(True)
        except Exception:
            raise
        finally:
            pass

    def __m_check_parameters(
        self, graph: AudioGraphService, document: UserSettingsDocument
    ) -> ServiceResult[bool]:
        """Every known node must accept its values; unknown nodes are left alone."""
        try:
            for node_id, node_cfg in document.m_get_nodes().items():
                live_node = graph.m_get_node(node_id).m_get_data()
                if live_node is None:
                    continue
                checked = live_node.m_validate_parameter_batch(dict(node_cfg.m_get_params()))
                if checked.m_is_err():
                    return self.c_Refuse(
                        f"{SettingsSchemaConstants.MSG_INVALID_NODE_PARAM} "
                        f"'{node_id}': {checked.m_get_message()}"
                    )
            return ServiceResult.s_Ok(True)
        except Exception:
            raise
        finally:
            pass

    def __m_check_environment(
        self, graph: AudioGraphService, document: UserSettingsDocument
    ) -> ServiceResult[bool]:
        """Nodes this app does not offer must not be wired, heard or shown."""
        try:
            policy = self.__m_env_policy
            wired = policy.m_validate_edges(document.m_get_edges(), graph)
            if wired.m_is_err():
                return wired
            heard = policy.m_validate_audition_ids(
                document.m_get_audition().m_get_selected_ids(), graph
            )
            if heard.m_is_err():
                return heard
            for node_id in document.m_get_active_nodes():
                shown = policy.m_validate_node_id(node_id, graph)
                if shown.m_is_err():
                    return shown
            return ServiceResult.s_Ok(True)
        except Exception:
            raise
        finally:
            pass
