"""Puts the saved values of the settings file into the live nodes."""

from src.config.node_settings_model import NodeSettingsModel
from src.config.state_store_constants import StateStoreConstants
from src.dsp_core import (
    AudioNode,
    DspLog,
    IDeferrableDesignNode,
    ILinkedParameterNode,
    IPreparedDesignNode,
    IVoiceModelHost,
    NodeConfigMode,
    ServiceResult,
    StatusCode,
)
from src.dsp_graph import INodeGraphView


class SavedNodeSettingsApplier:
    """One bad value or node never costs the saved values of the others.

    A node that already has its saved settings runs on, and one with other settings takes them as
    a change of the user: gates, delay lines and what was learned stay as they are.
    """

    def __init__(self, graph: INodeGraphView) -> None:
        """Bind the graph whose nodes take the values."""
        try:
            self.__m_graph: INodeGraphView = graph
        except Exception as exc:
            raise ValueError("Failed to initialize SavedNodeSettingsApplier") from exc
        finally:
            pass

    def m_prepare(self, doc_nodes: dict[str, NodeSettingsModel]) -> bool:
        """Before m_apply, off the DSP thread: load speech detectors and design filters.

        False when a node could not prepare its detector.
        """
        try:
            is_prepared = True
            for live_node in self.__m_graph.m_get_all_nodes():
                node_cfg = doc_nodes.get(live_node.m_get_node_id())
                params = {} if node_cfg is None else dict(node_cfg.m_get_params())
                needs_reset = self.c_NeedsReset(live_node, node_cfg)
                if isinstance(live_node, IPreparedDesignNode):  # a failed one is made in m_apply
                    live_node.m_prepare_design(params, from_defaults=needs_reset)
                if isinstance(live_node, IVoiceModelHost):
                    loaded = live_node.m_prepare_vad_change(params, from_defaults=needs_reset)
                    is_prepared = loaded and is_prepared
            return is_prepared
        except Exception:
            return False
        finally:
            pass

    def m_apply(
        self,
        doc_nodes: dict[str, NodeSettingsModel],
        app_mode: NodeConfigMode,
        in_given_order: bool = False,
    ) -> ServiceResult[list[str]]:
        """Give every live node the settings of the document (runs on the DSP worker).

        in_given_order: see AudioNode.m_apply_saved_batch.

        Returns the rejected "<node>.<key>: <reason>" entries. A bad value or a failing
        node never discards the rest of that node's, or any other node's, saved config.
        """
        try:
            rejected: list[str] = []
            failed = False
            for live_node in self.__m_graph.m_get_all_nodes():
                nid = live_node.m_get_node_id()
                node_cfg = doc_nodes.get(nid)
                try:
                    if isinstance(live_node, IDeferrableDesignNode):
                        live_node.m_defer_design()  # not of the defaults that are cleared to
                    if self.c_ChangeRunning(live_node, node_cfg, in_given_order):
                        continue
                    cleared = live_node.m_clear_parameters()
                    was_reset = live_node.m_reset()
                    if not cleared or not was_reset:
                        rejected.append(f"{nid}: {StateStoreConstants.MSG_NODE_NOT_RESET}")
                    if node_cfg is None:
                        switched = live_node.m_set_enabled(True)
                        mode_set = live_node.m_set_config_mode(app_mode)
                        if not switched or not mode_set:
                            rejected.append(f"{nid}: {StateStoreConstants.MSG_NODE_NOT_SWITCHED}")
                        continue
                    rejected.extend(
                        self.__m_apply_saved_node(live_node, node_cfg, in_given_order)
                    )
                except Exception as exc:
                    failed = True
                    reason = StateStoreConstants.MSG_NODE_BROKE
                    DspLog.s_Error(reason, nid, exc=exc)  # parked while the audio runs
                    rejected.append(f"{nid}: {reason}")
                finally:
                    if isinstance(live_node, IDeferrableDesignNode):
                        live_node.m_resume_design()
            if failed:
                return ServiceResult.s_Err(
                    StateStoreConstants.MSG_NODE_PARAMS_NOT_APPLIED,
                    code=StatusCode.ERROR,
                    data=rejected,
                )
            return ServiceResult.s_Ok(rejected)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_NeedsReset(live_node: AudioNode, node_cfg: NodeSettingsModel | None) -> bool:
        """Return True when a node has to start from its defaults to become as the document says.

        That is one without saved settings, with a value the document lacks or the node refuses,
        or one that failed too often and is left out until a reset.
        """
        try:
            if node_cfg is None or live_node.m_get_fault_state().m_is_tripped():
                return True
            saved = dict(node_cfg.m_get_params())
            if any(key not in saved for key in live_node.m_get_all_parameters()):
                return True
            return live_node.m_validate_parameter_batch(saved).m_is_err()
        except Exception:
            return True
        finally:
            pass

    @staticmethod
    def c_ChangeRunning(
        live_node: AudioNode, node_cfg: NodeSettingsModel | None, in_given_order: bool
    ) -> bool:
        """Give a node its saved settings without a reset; False when it needs one.

        A node that has them already is left alone, except for a detector that may be a stand-in.
        """
        try:
            if node_cfg is None or SavedNodeSettingsApplier.c_NeedsReset(live_node, node_cfg):
                return False
            params = dict(node_cfg.m_get_params())
            enabled, mode = node_cfg.m_is_enabled(), node_cfg.m_get_mode()
            is_same = (
                live_node.m_get_all_parameters() == params
                and live_node.m_is_enabled() == enabled
                and live_node.m_get_config_mode() == mode
            )
            if is_same and not isinstance(live_node, IVoiceModelHost):
                return True
            return live_node.m_apply_saved_batch(
                params, enabled, mode, in_given_order=in_given_order
            ).m_is_ok()
        except Exception as exc:
            raise RuntimeError(f"Failed changing a running node: {exc}") from exc
        finally:
            pass

    def __m_apply_saved_node(
        self, live_node: AudioNode, node_cfg: NodeSettingsModel, in_given_order: bool
    ) -> list[str]:
        """Apply one saved node: valid keys as one batch, single keys only if that fails too.

        The batch keeps rules that link keys (gate thresholds, AEC Basic strength, KD-028).
        """
        try:
            params = dict(node_cfg.m_get_params())
            enabled = node_cfg.m_is_enabled()
            mode = node_cfg.m_get_mode()
            if live_node.m_apply_saved_batch(params, enabled, mode, in_given_order).m_is_ok():
                return []
            nid = live_node.m_get_node_id()
            valid, rejected = SavedNodeSettingsApplier.s_SplitParams(live_node, params)
            if rejected and (
                live_node.m_apply_saved_batch(valid, enabled, mode, in_given_order).m_is_ok()
            ):
                return rejected
            switched = live_node.m_set_enabled(enabled)
            mode_set = live_node.m_set_config_mode(mode)
            if not switched or not mode_set:
                rejected.append(f"{nid}: {StateStoreConstants.MSG_NODE_NOT_SWITCHED}")
            for key, value in valid.items():
                res = live_node.m_set_parameter(key, value)
                if res.m_is_err():
                    live_node.m_restore_parameter(key, value)  # may keep it with a fallback
                    rejected.append(f"{nid}.{key}: {res.m_get_message()}")
            return rejected
        except Exception as exc:
            raise RuntimeError(f"Failed applying saved node settings: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_SplitParams(
        live_node: AudioNode,
        params: dict[str, object],
    ) -> tuple[dict[str, object], list[str]]:
        """Return the saved values the node accepts and one "<node>...: <reason>" per refusal.

        Linked values that are fine alone but do not fit together are refused as a group, so the
        node keeps its own (the equalizer its flat curve) instead of lists it can never use.
        """
        try:
            nid = live_node.m_get_node_id()
            valid: dict[str, object] = {}
            rejected: list[str] = []
            rejected_keys: set[str] = set()
            for key, value in params.items():
                checked = live_node.m_validate_parameter(key, value)
                if checked.m_is_ok():
                    valid[key] = value
                else:
                    rejected_keys.add(key)
                    rejected.append(f"{nid}.{key}: {checked.m_get_message()}")
            linked_keys = SavedNodeSettingsApplier.s_GetLinkedKeys(live_node)
            if linked_keys:
                linked_key_rejected = bool(rejected_keys & set(linked_keys))
                together = live_node.m_validate_parameter_batch(valid)
                if linked_key_rejected or together.m_is_err():
                    for key in linked_keys:
                        valid.pop(key, None)
                    reason = (
                        together.m_get_message()
                        if together.m_is_err()
                        else StateStoreConstants.MSG_SAVED_CURVE_NOT_USED
                    )
                    if together.m_is_err():
                        rejected.append(
                            f"{nid}: {reason}; {StateStoreConstants.MSG_SAVED_CURVE_NOT_USED}"
                        )
                    else:
                        rejected.append(f"{nid}: {reason}")
            return valid, rejected
        except Exception as exc:
            raise RuntimeError(f"Failed checking saved node parameters: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_GetLinkedKeys(live_node: AudioNode) -> tuple[str, ...]:
        """Return the keys the node can only take together; none for most nodes."""
        try:
            if not isinstance(live_node, ILinkedParameterNode):
                return ()
            return live_node.m_get_linked_parameter_keys()
        except Exception as exc:
            raise RuntimeError(f"Failed reading linked parameter keys: {exc}") from exc
        finally:
            pass
