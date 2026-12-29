"""dsp_graph public names snapshot tests (refactor stage S4.2)."""

import src.dsp_graph as dsp_graph


class TestPublicApi:
    """The package exports exactly the planned names."""

    def test_exports_snapshot(self) -> None:
        """Verify src.dsp_graph.__all__ matches the canonical export set."""
        try:
            expected_names = frozenset(
                {
                    "DspPackageInfo",
                    "InputPortRole",
                    "GraphConstants",
                    "GraphJsonKeys",
                    "GraphEdge",
                    "CompiledExecutionPlan",
                    "ExecutionPlanCompiler",
                    "FilterMessage",
                    "AudioGraphService",
                    "AuditionMode",
                    "AuditionConstants",
                    "AuditionSelection",
                    "AuditionShadowPool",
                    "ChainDelay",
                    "PipelineBlockOutput",
                    "INodeGraphView",
                    "PipelineFaultSummary",
                    "AudioPipelineService",
                    "AudioTapFanOut",
                }
            )
            assert set(dsp_graph.__all__) == expected_names
            for name in expected_names:
                assert hasattr(dsp_graph, name)
        except Exception:
            raise
        finally:
            pass

    def test_package_info_name(self) -> None:
        """Verify DspPackageInfo package identifier string."""
        try:
            assert dsp_graph.DspPackageInfo().m_get_package_name() == "src.dsp_graph"
        except Exception:
            raise
        finally:
            pass
