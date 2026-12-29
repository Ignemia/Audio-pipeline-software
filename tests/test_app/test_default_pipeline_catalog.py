"""DefaultPipelineCatalog: a node that cannot be built never silences the app unseen."""

import pytest

from src.app import DefaultPipelineCatalog
from src.app.launcher_constants import LauncherConstants
from src.config import RuntimeEnvironmentMode, RuntimeEnvironmentPolicy
from src.dsp_core import NodeIds, NodeRegistry, ServiceResult
from src.dsp_nodes.compressor import CompressorNode
from src.dsp_nodes.virtual_output import VirtualOutputNode


class TestDefaultPipelineCatalog:
    """One constructor is made to fail while the graph is built."""

    @staticmethod
    def c_Break(monkeypatch: pytest.MonkeyPatch, node_class: type) -> bool:
        """Let the constructor of node_class raise."""

        def _refuse(*_args: object, **_kwargs: object) -> None:
            """Stand in for the constructor."""
            raise OSError("no such device")

        try:
            monkeypatch.setattr(node_class, "__init__", _refuse)
            return True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("mode", list(RuntimeEnvironmentMode))
    def test_a_broken_node_is_named_and_left_out(
        self,
        mode: RuntimeEnvironmentMode,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        logged_failures: list[str],
    ) -> None:
        """The chain around it still leads from the microphone to the output."""
        try:
            policy = RuntimeEnvironmentPolicy(mode=mode)
            whole = DefaultPipelineCatalog.s_BuildGraph(policy).m_get_active_plan()
            assert capsys.readouterr().err == ""
            self.c_Break(monkeypatch, CompressorNode)
            plan = DefaultPipelineCatalog.s_BuildGraph(policy).m_get_active_plan()
            assert plan.m_has_complete_path
            expected = [nid for nid in whole.m_ordered_ids if nid != NodeIds.COMP]
            assert list(plan.m_ordered_ids) == expected
            told = capsys.readouterr().err
            assert "'Compressor'" in told and "no such device" not in told
            assert any("no such device" in line for line in logged_failures)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("mode", list(RuntimeEnvironmentMode))
    def test_no_way_to_the_output_stops_the_start(
        self,
        mode: RuntimeEnvironmentMode,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """An app that could only be silent says so instead of starting."""
        try:
            self.c_Break(monkeypatch, VirtualOutputNode)
            told = LauncherConstants.MSG_CHAIN_FAILED
            with pytest.raises(RuntimeError, match=told):
                DefaultPipelineCatalog.s_BuildGraph(RuntimeEnvironmentPolicy(mode=mode))
            assert "'Virtual Output'" in capsys.readouterr().err
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_catalog_entry_stops_the_start_with_its_reason(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """All nodes after it would be missing from a list that looks complete."""
        try:
            monkeypatch.setattr(
                NodeRegistry, "m_register", lambda *_args: ServiceResult.s_Err("id is taken")
            )
            with pytest.raises(RuntimeError, match="id is taken"):
                DefaultPipelineCatalog.s_BuildPolicy(RuntimeEnvironmentMode.FULL_WORKSTATION)
        except Exception:
            raise
        finally:
            pass
