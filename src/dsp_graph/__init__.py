"""Audio graph and pipeline library: DAG compilation, execution, and click-to-audition."""

from src import AppMetadata, PackageInfoBase, PackageStatus
from src.dsp_graph.audio_graph_service import AudioGraphService
from src.dsp_graph.audio_pipeline_service import AudioPipelineService
from src.dsp_graph.audition_constants import AuditionConstants
from src.dsp_graph.audition_mode import AuditionMode
from src.dsp_graph.audition_selection import AuditionSelection
from src.dsp_graph.audition_shadow_pool import AuditionShadowPool
from src.dsp_graph.compiled_execution_plan import CompiledExecutionPlan
from src.dsp_graph.crossfade_mixer import CrossfadeMixer
from src.dsp_graph.graph_constants import GraphConstants, GraphJsonKeys
from src.dsp_graph.graph_edge import GraphEdge
from src.dsp_graph.input_port_role import InputPortRole
from src.dsp_graph.pipeline_block_output import PipelineBlockOutput
from src.dsp_graph.pipeline_fault_summary import PipelineFaultSummary
from src.dsp_graph.shadow_slot import ShadowSlot


class DspPackageInfo(PackageInfoBase):
    """Identity descriptor for the DSP and graph pipeline package."""

    PACKAGE_NAME: str = "src.dsp_graph"

    def get_package_name(self) -> str:
        """Return the fully qualified package name."""
        return self.PACKAGE_NAME

    def get_version(self) -> str:
        """Return the package version."""
        return AppMetadata.VERSION

    def get_status(self) -> PackageStatus:
        """Return the package lifecycle status."""
        return PackageStatus.READY


__all__ = [
    "DspPackageInfo",
    "InputPortRole",
    "GraphConstants",
    "GraphJsonKeys",
    "GraphEdge",
    "CompiledExecutionPlan",
    "AudioGraphService",
    "AuditionMode",
    "AuditionConstants",
    "AuditionSelection",
    "CrossfadeMixer",
    "ShadowSlot",
    "AuditionShadowPool",
    "PipelineBlockOutput",
    "PipelineFaultSummary",
    "AudioPipelineService",
]
