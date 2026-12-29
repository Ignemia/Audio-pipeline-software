"""The chains behind the first-start question "What do you mostly do?" (M16 plan, section 5)."""

from copy import deepcopy
from typing import ClassVar

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.enums import UsageProfile
from src.config.settings_json_keys import SettingsJsonKeys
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

    TEXTS: ClassVar[dict[UsageProfile, tuple[str, str]]] = {
        UsageProfile.LIGHT_GAMING: (
            "Gaming on a modest PC",
            "Takes out background noise with little work for your computer.",
        ),
        UsageProfile.STUDIO_STREAMING: (
            "Streaming with a good microphone",
            "Keeps the natural sound of your voice. The voice comes a little later than in the "
            "other profiles, so set the same delay for your camera and game.",
        ),
        UsageProfile.GAME_STREAMING: (
            "Gaming with friends or a small stream",
            "A clear and even voice for Discord and your stream.",
        ),
        UsageProfile.NOISY_HEADSET: (
            "A headset in a loud place",
            "Lifts quiet speech, holds back shouting and removes fans and keyboards.",
        ),
        UsageProfile.MEETINGS: (
            "Meetings with loudspeakers",
            "Removes the echo of your speakers and the room, and strong background noise.",
        ),
        UsageProfile.CALLS_AND_CARE: (
            "Calls where every word counts",
            "Gentle and natural, for therapy, lessons and support.",
        ),
    }

    @staticmethod
    def c_SpeechGate(preset: SpeechGatePresetId) -> dict[str, object]:
        """Return a speech gate preset with the short lookahead for conversations."""
        try:
            values = SpeechGatePresetCatalog.c_GetPreset(preset.value) or {}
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
    def c_Overrides(profile: UsageProfile) -> dict[str, dict[str, object]]:
        """Return the nodes between microphone and output, with what differs from the defaults."""
        try:
            talking = UsageProfileCatalog.c_SpeechGate(SpeechGatePresetId.CONVERSATION)
            balanced = UsageProfileCatalog.c_Denoise(DenoisePresetId.BALANCED)
            if profile == UsageProfile.LIGHT_GAMING:
                return {
                    NodeIds.HPF: {},
                    NodeIds.SPEECH_GATE: talking,
                    NodeIds.DENOISE: balanced,
                    NodeIds.COMP: {},
                }
            if profile == UsageProfile.STUDIO_STREAMING:
                return {
                    NodeIds.HPF: {},
                    NodeIds.SPEECH_GATE: {},
                    NodeIds.DENOISE: UsageProfileCatalog.c_Denoise(DenoisePresetId.NATURAL),
                    NodeIds.LIMITER: {},
                }
            if profile == UsageProfile.GAME_STREAMING:
                return {
                    NodeIds.HPF: {},
                    NodeIds.SPEECH_GATE: talking,
                    NodeIds.DENOISE: balanced,
                    NodeIds.COMP: {},
                    NodeIds.LIMITER: {},
                }
            if profile == UsageProfile.NOISY_HEADSET:
                return {
                    NodeIds.HPF: {},
                    NodeIds.SPEECH_GATE: UsageProfileCatalog.c_SpeechGate(
                        SpeechGatePresetId.WHISPER_SENSITIVE
                    ),
                    NodeIds.DENOISE: balanced,
                    NodeIds.COMP: CompressorPresetCatalog.PRESETS[CompressorPresetId.UNIFORM.value],
                    NodeIds.LIMITER: {},
                }
            if profile == UsageProfile.MEETINGS:
                return {
                    NodeIds.AEC: {AecParamKeys.DEREVERB_ENABLED: True},
                    NodeIds.HPF: {},
                    NodeIds.SPEECH_GATE: talking,
                    NodeIds.DENOISE: UsageProfileCatalog.c_Denoise(DenoisePresetId.STRONG),
                    NodeIds.COMP: {},
                    NodeIds.LIMITER: {},
                }
            if profile == UsageProfile.CALLS_AND_CARE:
                return {
                    NodeIds.AEC: {},
                    NodeIds.HPF: {},
                    NodeIds.SPEECH_GATE: talking,
                    NodeIds.DENOISE: balanced,
                    NodeIds.COMP: UsageProfileCatalog.CARE_COMPRESSOR,
                    NodeIds.LIMITER: {},
                }
            return {}
        except Exception as exc:
            raise RuntimeError(f"Unknown profile: {profile}") from exc
        finally:
            pass

    @staticmethod
    def s_Get(profile: UsageProfile) -> dict[str, dict[str, object]]:
        """Return the full parameters of each node between microphone and output, in order."""
        try:
            defaults = DefaultSettingsFactory.DEFAULT_NODE_PARAMS
            return {
                node_id: {**deepcopy(defaults[node_id]), **deepcopy(values)}
                for node_id, values in UsageProfileCatalog.c_Overrides(profile).items()
            }
        except Exception:
            return {}
        finally:
            pass

    @staticmethod
    def s_AsksForEarbuds(profile: UsageProfile) -> bool:
        """Return True where echo cancellation is left out with earbuds or headphones."""
        try:
            return profile == UsageProfile.CALLS_AND_CARE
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
                    SettingsJsonKeys.PROFILE_TITLE: title,
                    SettingsJsonKeys.PROFILE_TEXT: text,
                    SettingsJsonKeys.PROFILE_ASKS_EARBUDS: UsageProfileCatalog.s_AsksForEarbuds(
                        profile
                    ),
                }
                for profile, (title, text) in UsageProfileCatalog.TEXTS.items()
            ]
        except Exception:
            return []
        finally:
            pass
