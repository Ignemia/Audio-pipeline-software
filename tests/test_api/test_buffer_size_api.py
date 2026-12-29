"""PUT /api/global and the buffer size: all presets, persistence and the match with the mic."""

from pathlib import Path

from src.audio import DeviceJsonKeys
from src.config import RuntimeEnvironmentMode
from tests.support.api_harness import ApiHarness
from tests.support.mock_audio_backend_provider import MockAudioBackendProvider


class TestBufferSizeApi:
    """The buffer size through the settings API."""

    def test_api_global_accepts_expanded_presets_and_persists_8192(self, tmp_path: Path) -> None:
        """PUT /api/global accepts all expanded buffer presets, rejects invalid, and persists."""
        cfg_dir = tmp_path / "cfg"
        rec_dir = tmp_path / "rec"
        h1 = ApiHarness(cfg_dir, rec_dir, RuntimeEnvironmentMode.FULL_WORKSTATION)
        try:
            for size in (512, 1024, 2048, 4096, 8192):
                code, resp = h1.m_request_json("PUT", "/api/global", {"buffer": size})
                assert code == 200, (size, resp)
                assert resp["data"]["engine_config"]["buffer_size"] == size

            bad_code, _ = h1.m_request_json("PUT", "/api/global", {"buffer": 384})
            assert bad_code == 400
        except Exception:
            raise
        finally:
            h1.m_shutdown()

        h2 = ApiHarness(cfg_dir, rec_dir, RuntimeEnvironmentMode.FULL_WORKSTATION)
        try:
            code, state = h2.m_request_json("GET", "/api/state")
            assert code == 200
            assert state["data"]["engine_config"]["buffer_size"] == 8192
        except Exception:
            raise
        finally:
            h2.m_shutdown()

    def test_api_global_auto_matches_buffer_on_mic_change_and_allows_override(
        self, tmp_path: Path
    ) -> None:
        """Switching mic auto-selects its recommended buffer; explicit user buffer overrides."""
        backend = MockAudioBackendProvider()
        backend.m_devices[1][DeviceJsonKeys.DEFAULT_HIGH_INPUT_LATENCY] = 0.010
        backend.m_devices[2][DeviceJsonKeys.DEFAULT_HIGH_INPUT_LATENCY] = 0.020
        h = ApiHarness(
            tmp_path / "cfg", tmp_path / "rec", RuntimeEnvironmentMode.FULL_WORKSTATION, backend
        )
        try:
            # Verify /api/devices exposes latency and recommended buffer size
            dev_code, dev_resp = h.m_request_json("GET", "/api/devices")
            assert dev_code == 200
            inputs = dev_resp["data"][DeviceJsonKeys.INPUTS]
            by_idx = {int(d[DeviceJsonKeys.INDEX]): d for d in inputs}
            assert by_idx[1][DeviceJsonKeys.RECOMMENDED_BUFFER_SIZE] == 512
            assert by_idx[2][DeviceJsonKeys.RECOMMENDED_BUFFER_SIZE] == 1024

            # Switching to device 2 without explicit buffer auto-sets 1024
            code, resp = h.m_request_json("PUT", "/api/global", {"input_device_index": 2})
            assert code == 200, resp
            assert resp["data"]["engine_config"]["buffer_size"] == 1024

            # User overrides buffer manually afterward; override must stick
            code, resp = h.m_request_json("PUT", "/api/global", {"buffer": 256})
            assert code == 200, resp
            assert resp["data"]["engine_config"]["buffer_size"] == 256

            # Switching back to device 1 without explicit buffer auto-sets 512
            code, resp = h.m_request_json("PUT", "/api/global", {"input_device_index": 1})
            assert code == 200, resp
            assert resp["data"]["engine_config"]["buffer_size"] == 512

            # Switching to device 2 WITH explicit buffer honors the user's explicit value
            code, resp = h.m_request_json(
                "PUT", "/api/global", {"input_device_index": 2, "buffer": 2048}
            )
            assert code == 200, resp
            assert resp["data"]["engine_config"]["buffer_size"] == 2048
        except Exception:
            raise
        finally:
            h.m_shutdown()
