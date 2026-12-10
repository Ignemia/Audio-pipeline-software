"""VirtualCableDetector: name-pattern detection, user flags, flag normalisation (Task 21-002A)."""

from src.audio import VirtualCableConstants, VirtualCableDetector, VirtualOutputSource


class TestVirtualCableDetector:
    """Auto-detects virtual-mic feeds, ignores listening sinks, merges user flags."""

    def test_known_virtual_inputs_are_auto_detected(self) -> None:
        """VB-Cable, VoiceMeeter, Sonar Microphone and Steam Streaming Microphone match."""
        try:
            det = VirtualCableDetector()
            for name in (
                "CABLE Input (VB-Audio Virtual Cable)",
                "CABLE-A Input (VB-Audio Cable A)",
                "VoiceMeeter Input (VB-Audio VoiceMeeter VAIO)",
                "VoiceMeeter Aux Input (VB-Audio VoiceMeeter AUX VAIO)",
                "SteelSeries Sonar - Microphone (SteelSeries Sonar Virtual Audio Device)",
                "Speakers (Steam Streaming Microphone)",
                "Line 1 (Virtual Audio Cable)",
            ):
                assert det.m_is_auto_virtual(name), name
                assert det.m_get_source(name, ()) == VirtualOutputSource.AUTO
        except Exception:
            raise
        finally:
            pass

    def test_listening_sinks_and_hardware_are_not_virtual_inputs(self) -> None:
        """Sonar Chat/Gaming/Media, Steam Streaming Speakers and real devices stay ordinary."""
        try:
            det = VirtualCableDetector()
            for name in (
                "SteelSeries Sonar - Chat (SteelSeries Sonar Virtual Audio Device)",
                "SteelSeries Sonar - Gaming (SteelSeries Sonar Virtual Audio Device)",
                "SteelSeries Sonar - Media (SteelSeries Sonar Virtual Audio Device)",
                "Speakers (Steam Streaming Speakers)",
                "Speakers (M-Audio M-Track Solo and Duo)",
                "",
            ):
                assert not det.m_is_auto_virtual(name), name
                assert det.m_get_source(name, ()) is None
        except Exception:
            raise
        finally:
            pass

    def test_user_flags_mark_devices_and_auto_wins(self) -> None:
        """A flagged ordinary device reads USER; a flagged auto device still reads AUTO."""
        try:
            det = VirtualCableDetector()
            flags = ("Speakers (Realtek USB2.0 Audio)", "CABLE Input (VB-Audio Virtual Cable)")
            assert det.m_get_source(flags[0], flags) == VirtualOutputSource.USER
            assert det.m_get_source(flags[1], flags) == VirtualOutputSource.AUTO
            assert det.m_is_virtual(flags[0], flags)
            assert not det.m_is_virtual("Speakers (Other)", flags)
        except Exception:
            raise
        finally:
            pass

    def test_flag_normalisation_trims_dedupes_and_caps(self) -> None:
        """Flags are trimmed, de-duplicated in order, blanks/non-strings dropped, capped."""
        try:
            norm = VirtualCableDetector.s_NormalizeFlags([" A ", "B", "A", "", 7, "C"])
            assert norm == ("A", "B", "C")
            many = [f"Dev {i}" for i in range(VirtualCableConstants.MAX_USER_FLAGGED + 5)]
            assert len(VirtualCableDetector.s_NormalizeFlags(many)) == (
                VirtualCableConstants.MAX_USER_FLAGGED
            )
            assert VirtualCableDetector.s_NormalizeFlags("not a list") == ()
        except Exception:
            raise
        finally:
            pass

    def test_virtual_input_classification_distinguishes_virtual_and_physical_mics(self) -> None:
        """Virtual capture devices match m_is_virtual_input while physical mics do not."""
        try:
            det = VirtualCableDetector()
            for name in (
                "CABLE Output (VB-Audio Virtual Cable)",
                "VoiceMeeter Output (VB-Audio VoiceMeeter VAIO)",
                "SteelSeries Sonar - Microphone (SteelSeries Sonar Virtual Audio Device)",
                "Microphone (Steam Streaming Microphone)",
                "Stereo Mix (Realtek High Definition Audio)",
                "Line 1 (Virtual Audio Cable)",
            ):
                assert det.m_is_virtual_input(name), name
            for name in (
                "Microphone (USB microphone)",
                "Line 1/2 (M-Audio M-Track Solo and Duo)",
                "Headset Microphone (INZONE H9 II - Chat)",
                "Shure MV7",
                "",
            ):
                assert not det.m_is_virtual_input(name), name
        except Exception:
            raise
        finally:
            pass
