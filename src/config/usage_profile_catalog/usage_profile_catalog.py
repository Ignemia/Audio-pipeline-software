"""The chains behind the first-start question "What do you mostly do?" (M16 plan, section 5)."""

from copy import deepcopy
from typing import ClassVar

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.enums import UsageProfile
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.usage_profile_entry import UsageProfileEntry
from src.dsp_core import NodeIds
from src.dsp_nodes.aec import AecParamKeys
from src.dsp_nodes.compressor import (
    CompressorParamKeys,
    CompressorPresetCatalog,
    CompressorPresetId,
)
from src.dsp_nodes.denoise import DenoisePresetCatalog, DenoisePresetId
from src.dsp_nodes.speech_gate import (
    SpeechGateParamKeys,
    SpeechGatePresetCatalog,
    SpeechGatePresetId,
)


class UsageProfileCatalog:
    """Says which nodes and parameters each usage profile switches on.

    Only existing nodes and settings are used. The speech gate comes before AI Denoise in every
    chain, so the model can rest while nobody speaks.
    """

    TALKING_LOOKAHEAD_MS: int = 60  # keeps a conversation below ITU-T G.114's 150 ms
    CARE_COMPRESSOR: ClassVar[dict[str, object]] = {
        CompressorParamKeys.RATIO: 2.0,
        CompressorParamKeys.MAKEUP: 1.5,
        CompressorParamKeys.WHISPER_BOOST: 3.0,
        CompressorParamKeys.YELL_TAME: 30.0,
    }

    @staticmethod
    def c_SpeechGate(preset: SpeechGatePresetId) -> dict[str, object]:
        """Return a speech gate preset with the short lookahead for conversations."""
        try:
            values = SpeechGatePresetCatalog.c_GetPreset(preset.value)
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
            values = DenoisePresetCatalog.c_GetPreset(preset.value)
            if values is None:
                raise ValueError(f"No denoise preset: {preset.value}")
            return values
        except Exception as exc:
            raise RuntimeError("Denoise preset missing") from exc
        finally:
            pass

    @staticmethod
    def s_Profiles() -> dict[UsageProfile, UsageProfileEntry]:
        """Return every profile the first-start question offers, in the order it shows them."""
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
            }
        except Exception as exc:
            raise RuntimeError("Failed to list the usage profiles") from exc
        finally:
            pass

    @staticmethod
    def s_Get(profile: UsageProfile) -> dict[str, dict[str, object]]:
        """Return the full parameters of each node between microphone and output, in order."""
        try:
            entry = UsageProfileCatalog.s_Profiles().get(profile)
            if entry is None:
                return {}
            defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS
            return {
                node_id: {**deepcopy(defaults[node_id]), **deepcopy(values)}
                for node_id, values in entry.m_overrides.items()
            }
        except Exception:
            return {}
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

    @staticmethod
    def s_List() -> list[dict[str, object]]:
        """Return the choices for the first-start question."""
        try:
            return [
                {
                    SettingsJsonKeys.PROFILE_ID: profile.value,
                    SettingsJsonKeys.PROFILE_TITLE: entry.m_title,
                    SettingsJsonKeys.PROFILE_TEXT: entry.m_text,
                    SettingsJsonKeys.PROFILE_ASKS_EARBUDS: entry.m_asks_for_earbuds,
                }
                for profile, entry in UsageProfileCatalog.s_Profiles().items()
            ]
        except Exception:
            return []
        finally:
            pass
