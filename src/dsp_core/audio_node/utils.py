"""Applying and copying whole sets of node settings, scoped to AudioNode."""

from typing import TYPE_CHECKING

from src.dsp_core.audio_node_constants import AudioNodeConstants
from src.dsp_core.dsp_log import DspLog
from src.dsp_core.enums import NodeConfigMode
from src.dsp_core.i_latency_reporting_node import ILatencyReportingNode
from src.dsp_core.node_parameter_store import NodeParameterStore
from src.dsp_core.service_result import ServiceResult

if TYPE_CHECKING:
    from src.dsp_core.audio_node.audio_node import AudioNode


def Node_Delay_Samples(node: "AudioNode") -> int:
    """Return how far the output of node is behind its input; 0 for a node without a delay."""
    try:
        return node.m_get_latency_samples() if isinstance(node, ILatencyReportingNode) else 0
    except Exception:
        return 0
    finally:
        pass


def Params_Apply_Batch(
    node: "AudioNode",
    store: NodeParameterStore,
    params: dict[str, object],
    enabled: bool | None,
    mode: NodeConfigMode | None,
) -> ServiceResult[bool]:
    """Apply a checked batch as one change; the outermost batch takes back a failed one."""
    is_open: bool = False
    try:
        old = (store.m_copy_values(), node.m_is_enabled(), node.m_get_config_mode())
        is_outermost = store.m_begin_batch()
        is_open = True
        result = node.m_apply_batch_changes(params, enabled, mode)
        if result.m_is_ok() or not is_outermost:
            return result
        restored = Params_Restore_Snapshot(node, store, *old)
        if restored.m_is_err():
            DspLog.s_Warning(
                AudioNodeConstants.MSG_ROLLBACK_FAILED,
                node.m_get_node_id(),
                reason=restored.m_get_message(),
            )
        return result
    except Exception as exc:
        raise RuntimeError(f"Applying a batch of settings failed: {exc}") from exc
    finally:
        if is_open and store.m_end_batch():
            node.m_bump_param_version()


def Params_Apply_Each(
    node: "AudioNode",
    params: dict[str, object],
    enabled: bool | None,
    mode: NodeConfigMode | None,
) -> ServiceResult[bool]:
    """Make the changes of one batch in order and stop at the first refused one."""
    try:
        if enabled is not None and not node.m_set_enabled(enabled):
            return ServiceResult.s_Err(AudioNodeConstants.MSG_ENABLE_REFUSED, data=False)
        if mode is not None and not node.m_set_config_mode(mode):
            return ServiceResult.s_Err(AudioNodeConstants.MSG_MODE_REFUSED, data=False)
        for key, val in params.items():
            res = node.m_set_parameter(key, val)
            if res.m_is_err():
                return res
        return ServiceResult.s_Ok(True, AudioNodeConstants.MSG_BATCH_APPLIED)
    except Exception as exc:
        raise RuntimeError(f"Applying a batch of settings failed: {exc}") from exc
    finally:
        pass


def Params_Apply_Exact(
    node: "AudioNode", params: dict[str, object], enabled: bool, mode: NodeConfigMode
) -> ServiceResult[bool]:
    """Apply stored values as they are, also those that a preset key among them would replace.

    They are set in the order of the node's own keys, where a preset stands before the values
    it chooses, so the order in a settings file decides nothing.
    """
    try:
        places = {key: place for place, key in enumerate(node.m_parameters)}
        params = dict(sorted(params.items(), key=lambda item: places.get(item[0], len(places))))
        res = node.m_apply_parameter_batch(params, enabled=enabled, mode=mode)
        is_replaced = any(node.m_parameters.get(key) != value for key, value in params.items())
        if res.m_is_ok() and is_replaced:
            res = node.m_apply_parameter_batch(params)
        return res
    except Exception as exc:
        raise RuntimeError(f"Applying stored settings failed: {exc}") from exc
    finally:
        pass


def Params_Copy_From(
    node: "AudioNode", store: NodeParameterStore, source: "AudioNode"
) -> bool:
    """Give node the settings of source without clearing DSP state.

    A refused part returns False, is logged, and leaves node at its old parameter version.
    """
    try:
        kept_version = store.m_get_version()
        result = None
        if source.m_get_sample_rate() != node.m_get_sample_rate():
            result = node.m_set_sample_rate(source.m_get_sample_rate())
        if result is None or result.m_is_ok():
            source_params = source.m_get_all_parameters()
            store.m_prune_to(source_params)
            result = Params_Apply_Exact(
                node, source_params, source.m_is_enabled(), source.m_get_config_mode()
            )
        if result.m_is_err():
            store.m_set_version(kept_version)
            DspLog.s_Warning(
                AudioNodeConstants.MSG_COPY_FAILED,
                node.m_get_node_id(),
                reason=result.m_get_message(),
            )
            return False
        store.m_set_version(source.m_get_param_version())
        return True
    except Exception as exc:
        raise RuntimeError(f"Copying node settings failed: {exc}") from exc
    finally:
        pass


def Params_Restore_Snapshot(
    node: "AudioNode",
    store: NodeParameterStore,
    params: dict[str, object],
    enabled: bool,
    mode: NodeConfigMode,
) -> ServiceResult[bool]:
    """Bring node back to a snapshot with one batch, without clearing DSP state."""
    try:
        store.m_prune_to(params)
        changed = store.m_find_changes(params)
        enabled_delta = None if enabled == node.m_is_enabled() else enabled
        mode_delta = None if mode == node.m_get_config_mode() else mode
        res = node.m_apply_parameter_batch(changed, enabled=enabled_delta, mode=mode_delta)
        if res.m_is_ok() and store.m_values != params:
            res = node.m_apply_parameter_batch(params)
        if res.m_is_ok():  # a batch may derive values from others: set those that differ singly
            res = Params_Apply_Each(node, store.m_find_changes(params), None, None)
        if res.m_is_err():
            return res
        return ServiceResult.s_Ok(True, AudioNodeConstants.MSG_SNAPSHOT_RESTORED)
    except Exception as exc:
        raise RuntimeError(f"Snapshot restore failed: {exc}") from exc
    finally:
        pass
