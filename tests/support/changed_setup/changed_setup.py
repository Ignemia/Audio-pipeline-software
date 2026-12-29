"""The setup of somebody who changed everything."""

from collections.abc import Sequence
from copy import deepcopy
from itertools import pairwise
from typing import Any

from src.config import DefaultSettingsFactory, SettingsJsonKeys
from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.config.i_import_field_domain import IImportFieldDomain
from src.config.import_domain_messages import ImportDomainMessages
from src.config.settings_value_domain_resolver import SettingsValueDomainResolver
from src.dsp_core import NodeIds
from src.dsp_graph import AuditionSelection


class ChangedSetup:
    """Every value differs from the default one, so that a value that gets lost is noticed.

    A new parameter or global value is changed without being named here.
    """

    # The curve of the equalizer has to fit together, so it is given as a whole.
    EQ_PARAMS: dict[str, Any] = {
        "bandCount": 5,
        "frequencies": [50.0, 200.0, 900.0, 3500.0, 12000.0],
        "gains": [-3.0, 1.5, 2.0, -1.0, 4.5],
        "curveType": "handles",
        "slopes": [0.5, 0.0, -0.5, 1.0, 0.0],
        "slopeManual": [1, 0, 1, 1, 0],
        "lockHorizontal": False,
        "lockVertical": True,
        "outGain": 2.5,
    }
    OWN_PRESET: str = "p-mine"
    # Another order and without the compressor.
    CHAIN: tuple[str, ...] = (
        NodeIds.INPUT,
        NodeIds.AEC,
        NodeIds.HPF,
        NodeIds.GATE,
        NodeIds.SPEECH_GATE,
        NodeIds.DENOISE,
        NodeIds.EQ,
        NodeIds.LIMITER,
        NodeIds.OUTPUT,
    )
    ONE_VALUE_ONLY: frozenset[str] = frozenset({SettingsJsonKeys.SAMPLE_RATE})
    TEXTS: tuple[str, ...] = ("cpu", "changed")
    NUMBER: int = 7
    STEPS: tuple[float, ...] = (1, -1, 0.1, -0.1, 0.01)

    @staticmethod
    def c_Candidates(value: object, domain: IImportFieldDomain) -> list[object]:
        """Return values that may be allowed instead of this one."""
        try:
            if isinstance(value, bool):
                return [not value]
            if isinstance(value, (int, float)) and not domain.m_is_enumerated():
                return [value + step for step in ChangedSetup.STEPS]
            if isinstance(value, list):
                return [["changed"]]
            if domain.m_is_enumerated():
                bounds = domain.m_describe_bounds()
                return list(bounds.split(ImportDomainMessages.MEMBER_JOINER))
            return [*ChangedSetup.TEXTS, ChangedSetup.NUMBER]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Change(name: str, value: object, domain: IImportFieldDomain | None) -> object:
        """Return the first other value that the import accepts."""
        try:
            assert domain is not None, f"{name} has no list of allowed values"
            for candidate in ChangedSetup.c_Candidates(value, domain):
                parsed = domain.m_parse(candidate)
                if parsed is not None and parsed != value and domain.m_is_in_domain(parsed):
                    return parsed
            raise AssertionError(f"ChangedSetup finds no other value for {name}")
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Wires(chain: Sequence[str]) -> list[dict[str, str]]:
        """Return the wires that connect these nodes one after the other."""
        try:
            return [
                {"source_id": source, "target_id": target, "target_port": "main"}
                for source, target in pairwise(chain)
            ]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Document() -> dict[str, Any]:
        """Return the settings as they are saved."""
        try:
            domains = SettingsValueDomainResolver()
            document: dict[str, Any] = deepcopy(
                DefaultSettingsFactory.s_CreateDefaultDocument().m_to_dict()
            )
            for key, value in document[SettingsJsonKeys.GLOBAL].items():
                if key not in ChangedSetup.ONE_VALUE_ONLY:
                    document[SettingsJsonKeys.GLOBAL][key] = ChangedSetup.c_Change(
                        key, value, domains.m_resolve_global_field(key)
                    )
            for node_id, node in document[SettingsJsonKeys.NODES].items():
                node.update(enabled=False, bypassed=True, active_preset="mine")
                node[SettingsJsonKeys.MODE] = ChangedSetup.c_Change(
                    f"{node_id}.mode",
                    node[SettingsJsonKeys.MODE],
                    domains.m_resolve_node_control(SettingsJsonKeys.MODE),
                )
                for key, value in node[SettingsJsonKeys.PARAMS].items():
                    if node_id != NodeIds.EQ:
                        node[SettingsJsonKeys.PARAMS][key] = ChangedSetup.c_Change(
                            f"{node_id}.{key}", value, domains.m_resolve_node_field(node_id, key)
                        )
            equalizer = document[SettingsJsonKeys.NODES][NodeIds.EQ]
            equalizer[SettingsJsonKeys.PARAMS] = deepcopy(ChangedSetup.EQ_PARAMS)
            document[SettingsJsonKeys.GRAPH] = {
                SettingsJsonKeys.ACTIVE_NODES: list(ChangedSetup.CHAIN),
                SettingsJsonKeys.EDGES: ChangedSetup.s_Wires(ChangedSetup.CHAIN),
                SettingsJsonKeys.AUDITION: AuditionSelection.s_FromNodeIds(
                    [NodeIds.GATE]
                ).m_to_dict(),
            }
            for place in document[SettingsJsonKeys.LAYOUT][
                SettingsJsonKeys.NODE_POSITIONS
            ].values():
                place.update(x=place["x"] + 10.0, y=place["y"] + 20.0)
            document[SettingsJsonKeys.UI] = {"window_width": 1000, "window_height": 700}
            document[SettingsJsonKeys.EQ_PRESETS] = {
                "own": [
                    {
                        "id": ChangedSetup.OWN_PRESET,
                        "title": "Mine",
                        "hidden": True,
                        "curve": {
                            key: deepcopy(ChangedSetup.EQ_PARAMS[key])
                            for key in EqPresetLibraryConstants.CURVE_KEYS
                        },
                    }
                ],
                "hidden": ["walkie"],
            }
            return document
        except Exception:
            raise
        finally:
            pass
