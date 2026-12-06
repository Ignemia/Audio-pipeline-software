"""Minimal fake sounddevice module exposing FakeInputStream."""

from tests.support.fake_input_stream import FakeInputStream


class FakeSoundDeviceModule:
    """Fake sounddevice module exposing InputStream factory class."""

    InputStream: type[FakeInputStream] = FakeInputStream
