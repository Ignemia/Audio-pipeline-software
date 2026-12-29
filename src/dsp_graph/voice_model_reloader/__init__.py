"""Loads speech detectors off the DSP thread and swaps them in on it."""

from .voice_model_reloader import VoiceModelReloader

__all__ = ["VoiceModelReloader"]
