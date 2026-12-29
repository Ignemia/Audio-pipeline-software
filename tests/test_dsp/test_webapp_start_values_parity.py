"""The values the web app holds before the server answers are the ones of the backend."""

from typing import Any

from src.audio.enums import BufferSizePreset
from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.dsp_nodes.io_common import IoPresetCatalog
from tests.support.webapp_module_runner import WebappModuleRunner

PAGE_SCRIPT = """
const defaults = await import('./src/constants/pipelineDefaults.ts');
const { NODE_PRESETS } = await import('./src/constants/nodePresets.ts');
const { BUFFER_SIZE_OPTIONS } = await import('./src/constants/bufferSizePresets.ts');
const values = (node) => Object.fromEntries(
  Object.entries(NODE_PRESETS[node]).map(([id, preset]) => [id, preset.values]),
);
process.stdout.write(JSON.stringify({
  nodes: defaults.createDefaultNodeStates(),
  presets: { input: values('input'), output: values('output') },
  bufferSizes: BUFFER_SIZE_OPTIONS.map((option) => option.samples),
  window: defaults.WIN_BOUNDS,
}));
"""
# The page keeps these beside the parameters of a node; the server stores them on their own.
PAGE_ONLY_KEYS = {"mode", "bypassed"}


class TestWebappStartValuesParity:
    """A value changed on one side would show the user something the app does not do."""

    @staticmethod
    def c_Page() -> dict[str, Any]:
        """The start values as the webapp holds them."""
        try:
            return WebappModuleRunner.s_Evaluate(PAGE_SCRIPT)
        except Exception:
            raise
        finally:
            pass

    def test_node_defaults_are_the_factory_settings(self) -> None:
        """Every node starts with every parameter of the factory settings and its value."""
        try:
            page = {
                node: {key: value for key, value in state.items() if key not in PAGE_ONLY_KEYS}
                for node, state in self.c_Page()["nodes"].items()
            }
            assert page == DefaultSettingsFactory.DEFAULT_NODE_PARAMS
        except Exception:
            raise
        finally:
            pass

    def test_input_and_output_presets_are_the_catalog(self) -> None:
        """The same presets in the same order, with the same values."""
        try:
            presets = self.c_Page()["presets"]
            for node, catalog in (
                ("input", IoPresetCatalog.INPUT_PRESETS),
                ("output", IoPresetCatalog.OUTPUT_PRESETS),
            ):
                assert presets[node] == catalog, node
                assert list(presets[node]) == list(catalog), node
        except Exception:
            raise
        finally:
            pass

    def test_buffer_sizes_and_window_limits(self) -> None:
        """The page offers the block sizes the engine takes and the window sizes it stores."""
        try:
            page = self.c_Page()
            assert page["bufferSizes"] == [preset.value for preset in BufferSizePreset]
            assert page["window"] == {
                "MIN_W": SettingsSchemaConstants.MIN_WINDOW_WIDTH,
                "MAX_W": SettingsSchemaConstants.MAX_WINDOW_WIDTH,
                "MIN_H": SettingsSchemaConstants.MIN_WINDOW_HEIGHT,
                "MAX_H": SettingsSchemaConstants.MAX_WINDOW_HEIGHT,
                "DEFAULT_W": SettingsSchemaConstants.DEFAULT_WINDOW_WIDTH,
                "DEFAULT_H": SettingsSchemaConstants.DEFAULT_WINDOW_HEIGHT,
            }
        except Exception:
            raise
        finally:
            pass
