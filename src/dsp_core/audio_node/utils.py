"""Parameter dictionary helper utilities scoped to AudioNode."""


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
