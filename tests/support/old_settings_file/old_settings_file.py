"""The settings file of an old version of the app in which everything was changed."""

from copy import deepcopy
from typing import Any

from src.config import DefaultSettingsFactory, SettingsSchemaConstants
from src.dsp_core import NodeIds
from tests.support.changed_setup import ChangedSetup


class OldSettingsFile:
    """The file, and what today's app has to save from it.

    Each method takes one version back: it takes out of the file what came later and names what
    an upgrade changes on purpose. Everything it does not name has to stay.
    """

    CARDS_PER_ROW: int = 4
    # Parameters that came with a later version, with the value an old file gets for them.
    NEW_IN_V3_GATE: dict[str, object] = {
        "detectMode": "RMS",
        "rmsWindowMs": 15.0,
        "sidechainEnabled": True,
        "sidechainHpfHz": 250.0,
        "sidechainLpfHz": 4500.0,
        "autoFloorMargin": True,
        "lookaheadMs": 20.0,
    }
    NEW_IN_V4_COMP: dict[str, object] = {
        "detectMode": "RMS",
        "rmsWindowMs": 10.0,
        "sidechainHpfHz": 100.0,
        "autoRelease": True,
    }
    NEW_IN_V4_LIMITER: dict[str, object] = {"holdMs": 0.5, "autoRelease": True}
    FLAT_IN_V0: tuple[str, ...] = (
        "app_mode",
        SettingsSchemaConstants.REMOVED_OVERARCHING,
        "buffer_size",
        "input_device_name",
        SettingsSchemaConstants.REMOVED_HARDWARE_TIER,
    )

    def __init__(self, version: int) -> None:
        """Start with today's file and go back to the version."""
        try:
            self.m_content: dict[str, Any] = ChangedSetup.s_Document()
            self.m_content["global"]["usage_profile"] = "meetings"  # an upgrade says "skipped"
            self.m_expected: dict[str, Any] = deepcopy(self.m_content)
            self.__m_defaults: dict[str, Any] = (
                DefaultSettingsFactory.s_CreateDefaultDocument().m_to_dict()
            )
            steps_back = (
                self.__m_back_to_v11,
                self.__m_back_to_v10,
                self.__m_back_to_v9,
                self.__m_back_to_v8,
                self.__m_back_to_v7,
                self.__m_back_to_v6,
                self.__m_back_to_v5,
                self.__m_back_to_v4,
                self.__m_back_to_v3,
                self.__m_back_to_v2,
                self.__m_back_to_v1,
                self.__m_back_to_v0,
            )
            current = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            assert len(steps_back) == current, "a new version needs its step back"
            for step_back in steps_back[: current - version]:
                step_back()
            self.m_content["schema_version"] = version
        except Exception:
            raise
        finally:
            pass

    def __m_params(self, node_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
        """Return the parameters of a node in the file and as they are expected."""
        try:
            return (
                self.m_content["nodes"][node_id]["params"],
                self.m_expected["nodes"][node_id]["params"],
            )
        except Exception:
            raise
        finally:
            pass

    def __m_take_out(self, node_id: str, added: dict[str, object]) -> bool:
        """Leave out parameters that came later; an upgrade gives them these values."""
        try:
            saved, expected = self.__m_params(node_id)
            for key in added:
                del saved[key]
            expected.update(added)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_back_to_v11(self) -> bool:
        """The settings page had presets of its own; one of them had replaced the setup."""
        try:
            self.m_content["global"][SettingsSchemaConstants.REMOVED_OVERARCHING] = "far_noisy"
            self.m_expected["global"]["usage_profile"] = "skipped"
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_back_to_v10(self) -> bool:
        """The class of the computer was a setting; it goes."""
        try:
            self.m_content["global"][SettingsSchemaConstants.REMOVED_HARDWARE_TIER] = "budget"
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_back_to_v9(self) -> bool:
        """The step size was a factor of 1.65 lower, and the rate was a choice."""
        try:
            self.m_content["global"]["sample_rate"] = 44100
            saved, expected = self.__m_params(NodeIds.AEC)
            saved["stepSize"], expected["stepSize"] = 0.4, 0.66
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_back_to_v8(self) -> bool:
        """The cards were smaller and stood closer together; they are moved apart.

        Here they stand in the reversed order, each a tenth of a step beside the old grid.
        """
        try:
            saved = self.m_content["layout"]["node_positions"]
            expected = self.m_expected["layout"]["node_positions"]
            for number, card in enumerate(reversed(list(saved))):
                row, column = divmod(number, self.CARDS_PER_ROW)
                saved[card] = {"x": 63.0 + 230.0 * column, "y": 86.5 + 165.0 * row}
                expected[card] = {
                    "x": round(85.3 + 283.0 * column, 1),
                    "y": round(59.4 + 194.0 * row, 1),
                }
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_back_to_v7(self) -> bool:
        """There were no own presets, and the names of the presets meant other curves."""
        try:
            del self.m_content["eq_presets"]
            self.m_expected["eq_presets"] = self.__m_defaults["eq_presets"]
            self.m_expected["nodes"][NodeIds.EQ]["active_preset"] = None
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_back_to_v6(self) -> bool:
        """The curve had no slopes; every band gets an automatic one."""
        try:
            for params in self.__m_params(NodeIds.EQ):
                params["curveType"] = "bezier"
            band_count = len(ChangedSetup.EQ_PARAMS["gains"])
            return self.__m_take_out(
                NodeIds.EQ, {"slopes": [0.0] * band_count, "slopeManual": [0] * band_count}
            )
        except Exception:
            raise
        finally:
            pass

    def __m_back_to_v5(self) -> bool:
        """Denoise had the number of a card, and the question about the use was not asked."""
        try:
            del self.m_content["global"]["usage_profile"]
            self.m_expected["global"]["usage_profile"] = "skipped"
            self.__m_take_out(NodeIds.DENOISE, {"device": "gpu"})  # Inworld keeps a card
            self.__m_params(NodeIds.DENOISE)[0]["adapter"] = 1
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_back_to_v4(self) -> bool:
        """Denoise had other models; only its strength is kept."""
        try:
            del self.m_content["global"]["game_warning"]
            self.m_expected["global"]["game_warning"] = self.__m_defaults["global"]["game_warning"]
            self.m_content["nodes"][NodeIds.DENOISE]["params"] = {
                "model": "DeepFilterNet",
                "limit": 33.0,
            }
            self.m_expected["nodes"][NodeIds.DENOISE]["params"] = {
                "model": "auto",
                "limit": 33.0,
                "preset": "custom",
                "failPolicy": "dry",
                "stabilityMs": 20.0,
                "device": "auto",
                "gpuPriority": "auto",
            }
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_back_to_v3(self) -> bool:
        """Compressor and limiter had fewer parameters."""
        try:
            self.__m_take_out(NodeIds.COMP, self.NEW_IN_V4_COMP)
            return self.__m_take_out(NodeIds.LIMITER, self.NEW_IN_V4_LIMITER)
        except Exception:
            raise
        finally:
            pass

    def __m_back_to_v2(self) -> bool:
        """The noise gate had fewer parameters, and there was no speech gate."""
        try:
            self.__m_take_out(NodeIds.GATE, self.NEW_IN_V3_GATE)
            del self.m_content["nodes"][NodeIds.SPEECH_GATE]
            self.m_expected["nodes"][NodeIds.SPEECH_GATE] = self.__m_defaults["nodes"][
                NodeIds.SPEECH_GATE
            ]
            card = "node-speech-gate"
            del self.m_content["layout"]["node_positions"][card]
            self.m_expected["layout"]["node_positions"][card] = self.__m_defaults["layout"][
                "node_positions"
            ][card]
            chain = [node_id for node_id in ChangedSetup.CHAIN if node_id != NodeIds.SPEECH_GATE]
            for document in (self.m_content, self.m_expected):
                document["graph"].update(active_nodes=chain, edges=ChangedSetup.s_Wires(chain))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_back_to_v1(self) -> bool:
        """Only a chain and cards that nobody had touched are replaced; these stay."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_back_to_v0(self) -> bool:
        """Some global values stood outside the global section."""
        try:
            for key in self.FLAT_IN_V0:
                self.m_content[key] = self.m_content["global"].pop(key)
            return True
        except Exception:
            raise
        finally:
            pass
