"""The webapp starts with the node values, wiring and global values of the backend."""

from typing import Any

from src.config import DefaultSettingsFactory, OutputRoutingSettings, SettingsSchemaConstants
from src.dsp_core import NodeIds
from src.dsp_nodes.denoise import DenoiseParameterConfig
from src.dsp_nodes.virtual_output import VirtualOutputNode
from tests.support.webapp_module_runner import WebappModuleRunner

# The page keeps these beside a node's parameters; the backend keeps them on the node itself.
PAGE_ONLY_KEYS = ("mode", "bypassed")
READ_DEFAULTS = (
    "const page = await import('./src/constants/pipelineDefaults');"
    "console.log(JSON.stringify({ nodes: page.createDefaultNodeStates(),"
    " edges: page.createDefaultGraphEdges(), global: page.createDefaultGlobalState() }));"
)


class TestWebappDefaults:
    """Evaluates pipelineDefaults.ts, so a changed default cannot differ between the two."""

    def test_no_default_names_a_device(self) -> None:
        """A device of the maintainer's computer is no default for everybody."""
        try:
            defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS
            named = [defaults[node]["dev"] for node in (NodeIds.INPUT, NodeIds.ANC_INPUT)]
            assert [*named, defaults[NodeIds.OUTPUT]["dest"]] == ["", "", ""]
            assert VirtualOutputNode().m_get_all_parameters()["dest"] == ""
            legacy = SettingsSchemaConstants.LEGACY_DEFAULT_DEST
            assert OutputRoutingSettings(legacy).m_get_master_output_device() == ""
        except Exception:
            raise
        finally:
            pass

    def test_nodes_wiring_and_global_values_match_the_backend(self) -> None:
        """Every node's parameters, the default edges and the global settings are the same."""
        try:
            page: Any = WebappModuleRunner.s_Evaluate(READ_DEFAULTS)

            nodes = {
                node_id: {k: v for k, v in state.items() if k not in PAGE_ONLY_KEYS}
                for node_id, state in page["nodes"].items()
            }
            assert nodes == DefaultSettingsFactory.DEFAULT_NODE_PARAMS
            for key, value in DenoiseParameterConfig().m_get_defaults().items():
                assert nodes["denoise"][key] == value, key
            edges = [(edge["fromNode"], edge["toNode"]) for edge in page["edges"]]
            assert edges == list(DefaultSettingsFactory.DEFAULT_EDGE_CHAIN)
            document = DefaultSettingsFactory.s_CreateDefaultDocument()
            saved: Any = document.m_get_global_settings().m_to_dict()
            assert page["global"] == {
                "appMode": saved["app_mode"],
                "activeOverarching": saved["active_overarching"],
                "gameWarning": saved["game_warning"],
                "mic": saved["input_device_name"],
                "micSystem": saved["input_device_host_api"],
                "phones": saved["monitor_device_name"],
                "buffer": str(saved["buffer_size"]),
            }
            assert page["global"]["gameWarning"] is True
        except Exception:
            raise
        finally:
            pass
