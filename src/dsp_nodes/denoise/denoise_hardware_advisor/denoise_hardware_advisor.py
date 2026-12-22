"""Turn the detected graphics adapter into a tier and one engine for the session."""

from src.dsp_inference import GpuAdapterInfo, GpuVendor
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C
from src.dsp_nodes.denoise.enums import DenoiseEngineId, DenoiseGpuTier


class DenoiseHardwareAdvisor:
    """The tier table of plan section 1.2, resolved once at startup (section 14.1)."""

    @staticmethod
    def s_Tier(adapter: GpuAdapterInfo | None) -> DenoiseGpuTier:
        """Classify an adapter by vendor, name and dedicated memory."""
        try:
            if adapter is None:
                return DenoiseGpuTier.NONE
            if adapter.m_vram_mb < C.ENTRY_VRAM_MB:
                return DenoiseGpuTier.ENTRY
            laptop = C.LAPTOP_MARKER.lower() in adapter.m_name.lower()
            name = adapter.m_name.lower()
            nvidia = adapter.m_vendor == GpuVendor.NVIDIA and not laptop
            if nvidia and any(fragment.lower() in name for fragment in C.HIGH_NVIDIA_NAMES):
                return DenoiseGpuTier.HIGH_NVIDIA
            amd = adapter.m_vendor == GpuVendor.AMD and not laptop
            if amd and any(fragment.lower() in name for fragment in C.HIGH_AMD_NAMES):
                return DenoiseGpuTier.HIGH
            return DenoiseGpuTier.MEDIUM
        except Exception:
            return DenoiseGpuTier.NONE
        finally:
            pass

    @staticmethod
    def s_IsInworldUsable(tier: DenoiseGpuTier, runtime: dict[str, object]) -> bool:
        """Return True on a high-end NVIDIA card with a working runtime."""
        try:
            installed = bool(runtime.get("installed")) and not runtime.get("reason")
            return installed and tier == DenoiseGpuTier.HIGH_NVIDIA
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Candidates(tier: DenoiseGpuTier, inworld_usable: bool) -> tuple[DenoiseEngineId, ...]:
        """Return what suits this PC, best first. Only one is picked; nothing switches later."""
        try:
            if tier == DenoiseGpuTier.NONE:
                return (DenoiseEngineId.DPDFNET_2_CPU,)
            if tier == DenoiseGpuTier.ENTRY:
                return (DenoiseEngineId.DPDFNET_2,)
            engines = (DenoiseEngineId.DPDFNET_8, DenoiseEngineId.DPDFNET_2)
            if tier == DenoiseGpuTier.HIGH_NVIDIA and inworld_usable:
                return (DenoiseEngineId.INWORLD, *engines)
            return engines
        except Exception:
            return ()
        finally:
            pass

    @staticmethod
    def s_Pick(
        tier: DenoiseGpuTier,
        requested: str,
        inworld_usable: bool,
        installed_models: frozenset[str],
    ) -> DenoiseEngineId | None:
        """Choose the engine for this session; None when nothing suitable is installed.

        A manual choice that cannot run here falls back to the automatic pick, once, at startup.
        """
        try:
            has_gpu = tier != DenoiseGpuTier.NONE
            for engine in (DenoiseEngineId.DPDFNET_8, DenoiseEngineId.DPDFNET_2):
                if requested == engine.value and has_gpu and engine.value in installed_models:
                    return engine
            if requested == DenoiseEngineId.INWORLD.value and inworld_usable:
                return DenoiseEngineId.INWORLD
            for candidate in DenoiseHardwareAdvisor.s_Candidates(tier, inworld_usable):
                if candidate == DenoiseEngineId.INWORLD:
                    return candidate
                needed = candidate
                if candidate == DenoiseEngineId.DPDFNET_2_CPU:
                    needed = DenoiseEngineId.DPDFNET_2
                if needed.value in installed_models:
                    return candidate
            return None
        except Exception:
            return None
        finally:
            pass
