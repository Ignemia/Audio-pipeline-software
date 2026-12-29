"""The chains behind the first-start question "What do you mostly do?" (M16 plan, section 5)."""

from copy import deepcopy
from typing import ClassVar

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.enums import UsageProfile
from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_node_rules import SettingsNodeRules
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.usage_profile_entry import UsageProfileEntry
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import NodeIds, ServiceResult, StatusCode
from src.dsp_nodes.aec import AecParamKeys
from src.dsp_nodes.compressor import (
    CompressorParamKeys,
    CompressorPresetCatalog,
    CompressorPresetId,
)
from src.dsp_nodes.denoise import DenoiseParamKeys, DenoisePresetCatalog, DenoisePresetId
from src.dsp_nodes.eq import EqParamKeys, EqPresetCatalog, VoicePitch
from src.dsp_nodes.gate import GateParamKeys
from src.dsp_nodes.highpass import HpfParamKeys, HpfSlopeOrder
from src.dsp_nodes.limiter import LimiterParamKeys, LimiterReactionMode
from src.dsp_nodes.speech_gate import (
    SpeechGateParamKeys,
    SpeechGatePresetCatalog,
    SpeechGatePresetId,
)


class UsageProfileCatalog:
    """Says which nodes and parameters each usage profile switches on.

    Only existing nodes and settings are used. The speech gate comes before AI Denoise in every
    chain, so the model can rest while nobody speaks. The two setups for a microphone further
    away have the values of the presets of the settings page that they replace.
    """

    TALKING_LOOKAHEAD_MS: int = 60  # keeps a conversation below ITU-T G.114's 150 ms
    CARE_COMPRESSOR: ClassVar[dict[str, object]] = {
        CompressorParamKeys.RATIO: 2.0,
        CompressorParamKeys.MAKEUP: 1.5,
        CompressorParamKeys.WHISPER_BOOST: 3.0,
        CompressorParamKeys.YELL_TAME: 30.0,
    }
    FAR_QUIET_TRIM_DB: float = 5.0
    FAR_NOISY_TRIM_DB: float = 4.5
    FAR_QUIET_VALUES: ClassVar[dict[str, dict[str, object]]] = {
        NodeIds.HPF: {
            HpfParamKeys.CUTOFF: 65,
            HpfParamKeys.SLOPE: HpfSlopeOrder.ORDER_2.value,
        },
        NodeIds.GATE: {
            GateParamKeys.THRESH: -48.0,
            GateParamKeys.CLOSE_THRESH: -54.0,
            GateParamKeys.FLOOR: -40,
        },
        NodeIds.DENOISE: {
            DenoiseParamKeys.LIMIT: 22.0,
            DenoiseParamKeys.PRESET: DenoisePresetId.CUSTOM.value,
        },
        NodeIds.COMP: {
            CompressorParamKeys.THRESH: -26.0,
            CompressorParamKeys.RATIO: 4.5,
            CompressorParamKeys.MAKEUP: 6.5,
            CompressorParamKeys.WHISPER_BOOST: 5.5,
            CompressorParamKeys.YELL_TAME: 55.0,
        },
        NodeIds.LIMITER: {LimiterParamKeys.CEILING: -1.0},
    }
    FAR_NOISY_VALUES: ClassVar[dict[str, dict[str, object]]] = {
        NodeIds.HPF: {
            HpfParamKeys.CUTOFF: 85,
            HpfParamKeys.SLOPE: HpfSlopeOrder.ORDER_3.value,
        },
        NodeIds.GATE: {
            GateParamKeys.THRESH: -42.0,
            GateParamKeys.CLOSE_THRESH: -50.0,
            GateParamKeys.FLOOR: -80,
        },
        NodeIds.DENOISE: {
            DenoiseParamKeys.LIMIT: 40.0,
            DenoiseParamKeys.PRESET: DenoisePresetId.CUSTOM.value,
        },
        NodeIds.COMP: {
            CompressorParamKeys.THRESH: -24.0,
            CompressorParamKeys.RATIO: 4.0,
            CompressorParamKeys.MAKEUP: 5.5,
            CompressorParamKeys.WHISPER_BOOST: 1.5,
            CompressorParamKeys.YELL_TAME: 60.0,
        },
        NodeIds.LIMITER: {LimiterParamKeys.CEILING: -1.5},
    }

    @staticmethod
    def c_SpeechGate(preset: SpeechGatePresetId) -> dict[str, object]:
        """Return a speech gate preset with the short lookahead for conversations."""
        try:
            values = SpeechGatePresetCatalog.s_GetPreset(preset.value)
            if values is None:
                raise ValueError(f"No speech gate preset: {preset.value}")
            return {
                **values,
                SpeechGateParamKeys.LOOKAHEAD_MS: UsageProfileCatalog.TALKING_LOOKAHEAD_MS,
                SpeechGateParamKeys.PRESET: SpeechGatePresetId.CUSTOM.value,
            }
        except Exception as exc:
            raise RuntimeError("Speech gate preset missing") from exc
        finally:
            pass

    @staticmethod
    def c_Denoise(preset: DenoisePresetId) -> dict[str, object]:
        """Return the limit and the name of a denoise preset."""
        try:
            values = DenoisePresetCatalog.s_GetPreset(preset.value)
            if values is None:
                raise ValueError(f"No denoise preset: {preset.value}")
            return values
        except Exception as exc:
            raise RuntimeError("Denoise preset missing") from exc
        finally:
            pass

    @staticmethod
    def s_GetVoicePitch(active_preset: str | None) -> VoicePitch:
        """Return the pitch the equalizer preset in use is for; GENERAL when it names none."""
        try:
            name = active_preset or ""
            pitch = name.rpartition(":")[2]
            is_own = name.startswith(EqPresetLibraryConstants.ACTIVE_OWN_PREFIX)
            if is_own or pitch not in set(VoicePitch):
                return VoicePitch.GENERAL
            return VoicePitch(pitch)
        except Exception as exc:
            raise ValueError(f"No voice pitch in {active_preset!r}") from exc
        finally:
            pass

    @staticmethod
    def c_Equalizer(preset_id: str, pitch: VoicePitch) -> dict[str, object]:
        """Return the curve of a built-in voice preset for this voice, and its name."""
        try:
            preset = EqPresetCatalog.s_Find(preset_id)
            if preset is None:
                raise ValueError(f"No equalizer preset: {preset_id}")
            gains = [float(gain) for gain in preset.m_curves[pitch]]
            return {
                EqParamKeys.BAND_COUNT: len(gains),
                EqParamKeys.FREQUENCIES: list(EqPresetCatalog.FREQUENCIES),
                EqParamKeys.GAINS: gains,
                EqParamKeys.SLOPES: [0.0] * len(gains),
                EqParamKeys.SLOPE_MANUAL: [0] * len(gains),
                SettingsJsonKeys.ACTIVE_PRESET: EqPresetLibraryConstants.ACTIVE_PITCH_KEY.format(
                    preset=preset_id, pitch=pitch.value
                ),
            }
        except Exception as exc:
            raise RuntimeError("Equalizer preset missing") from exc
        finally:
            pass

    @staticmethod
    def c_FarChain(
        values: dict[str, dict[str, object]], eq_preset_id: str, pitch: VoicePitch
    ) -> dict[str, dict[str, object]]:
        """Return the default chain with these values, a voice preset and a smooth limiter."""
        try:
            smooth: dict[str, object] = {
                LimiterParamKeys.REACTION_MODE: LimiterReactionMode.SMOOTH.value
            }
            smooth.update(SettingsNodeRules.s_GetChosenValues(NodeIds.LIMITER, smooth))
            chosen = {
                **values,
                NodeIds.EQ: UsageProfileCatalog.c_Equalizer(eq_preset_id, pitch),
                NodeIds.LIMITER: {**values[NodeIds.LIMITER], **smooth},
            }
            between = DefaultSettingsFactory.DEFAULT_ACTIVE_NODE_IDS[1:-1]
            return {node_id: chosen.get(node_id, {}) for node_id in between}
        except Exception as exc:
            raise RuntimeError("Failed to build the chain for a far microphone") from exc
        finally:
            pass

    @staticmethod
    def s_Profiles(
        pitch: VoicePitch = VoicePitch.GENERAL,
    ) -> dict[UsageProfile, UsageProfileEntry]:
        """Return every profile the first-start question offers, in the order it shows them.

        A voice preset of the equalizer is the one for a voice of this pitch.
        """
        try:
            talking = UsageProfileCatalog.c_SpeechGate(SpeechGatePresetId.CONVERSATION)
            balanced = UsageProfileCatalog.c_Denoise(DenoisePresetId.BALANCED)
            return {
                UsageProfile.LIGHT_GAMING: UsageProfileEntry(
                    "Gaming on a modest PC",
                    "Takes out background noise with little work for your computer.",
                    {
                        NodeIds.HPF: {},
                        NodeIds.SPEECH_GATE: talking,
                        NodeIds.DENOISE: balanced,
                        NodeIds.COMP: {},
                    },
                ),
                UsageProfile.STUDIO_STREAMING: UsageProfileEntry(
                    "Streaming with a good microphone",
                    "Keeps the natural sound of your voice. The voice comes a little later than "
                    "in the other profiles, so set the same delay for your camera and game.",
                    {
                        NodeIds.HPF: {},
                        NodeIds.SPEECH_GATE: {},
                        NodeIds.DENOISE: UsageProfileCatalog.c_Denoise(DenoisePresetId.NATURAL),
                        NodeIds.LIMITER: {},
                    },
                ),
                UsageProfile.GAME_STREAMING: UsageProfileEntry(
                    "Gaming with friends or a small stream",
                    "A clear and even voice for Discord and your stream.",
                    {
                        NodeIds.HPF: {},
                        NodeIds.SPEECH_GATE: talking,
                        NodeIds.DENOISE: balanced,
                        NodeIds.COMP: {},
                        NodeIds.LIMITER: {},
                    },
                ),
                UsageProfile.NOISY_HEADSET: UsageProfileEntry(
                    "A headset in a loud place",
                    "Lifts quiet speech, holds back shouting and removes fans and keyboards.",
                    {
                        NodeIds.HPF: {},
                        NodeIds.SPEECH_GATE: UsageProfileCatalog.c_SpeechGate(
                            SpeechGatePresetId.WHISPER_SENSITIVE
                        ),
                        NodeIds.DENOISE: balanced,
                        NodeIds.COMP: CompressorPresetCatalog.PRESETS[
                            CompressorPresetId.UNIFORM.value
                        ],
                        NodeIds.LIMITER: {},
                    },
                ),
                UsageProfile.MEETINGS: UsageProfileEntry(
                    "Meetings with loudspeakers",
                    "Removes the echo of your speakers and the room, and strong background noise.",
                    {
                        NodeIds.AEC: {AecParamKeys.DEREVERB_ENABLED: True},
                        NodeIds.HPF: {},
                        NodeIds.SPEECH_GATE: talking,
                        NodeIds.DENOISE: UsageProfileCatalog.c_Denoise(DenoisePresetId.STRONG),
                        NodeIds.COMP: {},
                        NodeIds.LIMITER: {},
                    },
                ),
                UsageProfile.CALLS_AND_CARE: UsageProfileEntry(
                    "Calls where every word counts",
                    "Gentle and natural, for therapy, lessons and support.",
                    {
                        NodeIds.AEC: {},
                        NodeIds.HPF: {},
                        NodeIds.SPEECH_GATE: talking,
                        NodeIds.DENOISE: balanced,
                        NodeIds.COMP: UsageProfileCatalog.CARE_COMPRESSOR,
                        NodeIds.LIMITER: {},
                    },
                    m_asks_for_earbuds=True,
                ),
                UsageProfile.FAR_QUIET: UsageProfileEntry(
                    "Microphone further away, quiet room",
                    "For a desk microphone 30 to 50 cm away. Lifts your voice and keeps it warm.",
                    UsageProfileCatalog.c_FarChain(
                        UsageProfileCatalog.FAR_QUIET_VALUES, "radio", pitch
                    ),
                    m_input_trim_db=UsageProfileCatalog.FAR_QUIET_TRIM_DB,
                ),
                UsageProfile.FAR_NOISY: UsageProfileEntry(
                    "Microphone further away, noisy place",
                    "Lifts your voice and removes much more noise, like traffic or a fan.",
                    UsageProfileCatalog.c_FarChain(
                        UsageProfileCatalog.FAR_NOISY_VALUES, "clarity", pitch
                    ),
                    m_input_trim_db=UsageProfileCatalog.FAR_NOISY_TRIM_DB,
                ),
            }
        except Exception as exc:
            raise RuntimeError("Failed to list the usage profiles") from exc
        finally:
            pass

    @staticmethod
    def s_Get(
        profile: UsageProfile, pitch: VoicePitch = VoicePitch.GENERAL
    ) -> ServiceResult[dict[str, dict[str, object]]]:
        """Return the full parameters of each node between microphone and output, in order.

        A node that uses one of its presets by name has that name with them, as ACTIVE_PRESET.
        """
        try:
            entry = UsageProfileCatalog.s_Profiles(pitch).get(profile)
            if entry is None:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_PROFILE, StatusCode.INVALID_PARAMETER
                )
            defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS
            return ServiceResult.s_Ok(
                {
                    node_id: {**deepcopy(defaults[node_id]), **deepcopy(values)}
                    for node_id, values in entry.m_overrides.items()
                }
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, SettingsSchemaConstants.MSG_PROFILE_FAILED
            )
        finally:
            pass

    @staticmethod
    def s_GetInputTrimDb(profile: UsageProfile) -> float | None:
        """Return the level a profile gives the microphone; None keeps the user's own."""
        try:
            return UsageProfileCatalog.s_Profiles()[profile].m_input_trim_db
        except Exception as exc:
            raise RuntimeError("Failed to read the level of the usage profile") from exc
        finally:
            pass

    @staticmethod
    def s_AsksForEarbuds(profile: UsageProfile) -> bool:
        """Return True where echo cancellation is left out with earbuds or headphones."""
        try:
            entry = UsageProfileCatalog.s_Profiles().get(profile)
            return entry is not None and entry.m_asks_for_earbuds
        except Exception:
            return False
        finally:
            pass
