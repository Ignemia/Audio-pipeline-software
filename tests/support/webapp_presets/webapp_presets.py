"""The presets a user can pick on the web page, for tests of the nodes that take them."""

from functools import lru_cache

from tests.support.webapp_module_runner import WebappModuleRunner

PAGE_SCRIPT = """
const { NODE_PRESETS } = await import('./src/constants/nodePresets.ts');
process.stdout.write(JSON.stringify(Object.fromEntries(
  Object.entries(NODE_PRESETS).map(([node, presets]) => [node, Object.fromEntries(
    Object.entries(presets).map(([id, preset]) => [id, preset.values]),
  )]),
)));
"""


class WebappPresets:
    """The page is the only place that holds the presets of most nodes."""

    @staticmethod
    @lru_cache(maxsize=1)
    def c_ReadPage() -> dict[str, dict[str, dict[str, object]]]:
        """Return node id to preset id to values; a skipped test asks again."""
        try:
            pages: dict[str, dict[str, dict[str, object]]] = WebappModuleRunner.s_Evaluate(
                PAGE_SCRIPT
            )
            return pages
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Get(node_id: str) -> dict[str, dict[str, object]]:
        """Return the presets of one node in the order of the page."""
        try:
            return {
                name: dict(values) for name, values in WebappPresets.c_ReadPage()[node_id].items()
            }
        except Exception:
            raise
        finally:
            pass
