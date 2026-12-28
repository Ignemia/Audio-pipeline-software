"""Parameter dictionary helper utilities scoped to AudioNode."""

from typing import Any

from src.dsp_core.audio_node_constants import AudioNodeConstants
from src.dsp_core.service_result import ServiceResult


def Params_Prune_Obsolete(current: dict[str, object], target: dict[str, object]) -> bool:
    """Remove keys from current that are absent in target."""
    removed: bool = False
    try:
        if current is None or target is None:
            return False
        for obsolete_key in list(current.keys()):
            if obsolete_key not in target:
                current.pop(obsolete_key, None)
                removed = True
        return removed
    except Exception:
        return False
    finally:
        pass


def Params_Diff_Changed(
    current: dict[str, object],
    target: dict[str, object],
) -> dict[str, object]:
    """Return subset of target entries missing or changed compared to current."""
    changed: dict[str, object] = {}
    try:
        if current is None or target is None:
            return changed
        changed = {
            key: val
            for key, val in target.items()
            if key not in current or current[key] != val
        }
        return changed
    except Exception:
        return {}
    finally:
        pass


def Params_Restore_Snapshot(
    node: Any, params: dict[str, object], enabled: bool, mode: Any
) -> ServiceResult[bool]:
    """Bring node back to a snapshot with one batch, without clearing DSP state."""
    try:
        Params_Prune_Obsolete(node.m_parameters, params)
        changed = Params_Diff_Changed(node.m_parameters, params)
        enabled_delta = None if enabled == node.m_enabled else enabled
        mode_delta = None if mode == node.m_config_mode else mode
        res = node.m_apply_parameter_batch(changed, enabled=enabled_delta, mode=mode_delta)
        if res.m_is_ok() and node.m_parameters != params:
            res = node.m_apply_parameter_batch(params)
        if res.m_is_err():
            return res
        return ServiceResult.s_Ok(True, AudioNodeConstants.MSG_SNAPSHOT_RESTORED)
    except Exception as exc:
        raise RuntimeError(f"Snapshot restore failed: {exc}") from exc
    finally:
        pass
