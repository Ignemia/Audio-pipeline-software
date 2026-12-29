"""Settings schema 10: the step size is the learning rate limit itself, the rate 48 kHz."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.config import (
    LocalJsonSettingsRepository,
    PipelineStateStoreService,
    SettingsSchemaConstants,
    SettingsSchemaMigrator,
)
from src.dsp_core import NodeConfigMode, NodeIds
from src.dsp_nodes.aec import AecConstants, AecParamKeys
from src.dsp_nodes.aec.aec_parameter_config import AecParameterConfig
from src.dsp_nodes.aec.shadow_weight_adapter import ShadowWeightAdapter

STEP = AecParamKeys.STEP_SIZE


class TestSchemaV10Migration:
    """Saved setups learn exactly as fast as before, and the whole slider does something."""

    @staticmethod
    def s_OldLimit(step_size: float) -> float:
        """Return the limit that the canceller of schema 9 made of its setting."""
        try:
            return min(0.85, max(0.20, step_size * 1.65))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Upgraded(params: dict[str, Any], version: int = SettingsSchemaConstants.SCHEMA_V9) -> Any:
        """Return the parameters of the echo canceller after the upgrade."""
        try:
            nodes: dict[str, object] = {"node-aec": {"params": params}}
            raw: dict[str, object] = {"schema_version": version, "nodes": nodes}
            result = SettingsSchemaMigrator.s_Migrate(raw)
            assert result.m_is_ok(), result.m_get_message()
            data: Any = result.m_get_data()
            assert data["schema_version"] == SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            return data["nodes"]["node-aec"]["params"]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "saved", [0.05, 0.1, 0.12, 0.1225, 0.2, 0.3475, 0.4375, 0.45, 0.496, 0.5, 0.52, 0.6, 0.85]
    )
    def test_the_effective_step_stays_the_same(self, saved: float) -> None:
        """Compared as the 32-bit number the filter calculates with."""
        try:
            converted = self.s_Upgraded({STEP: saved})[STEP]
            assert AecConstants.MIN_STEP_SIZE <= converted <= AecConstants.MAX_STEP_SIZE
            effective = ShadowWeightAdapter.c_StepLimit(converted)
            assert np.float32(effective) == np.float32(self.s_OldLimit(saved))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("strength", [0, 1, 4, 5, 33, 55, 75, 88, 100])
    def test_basic_strength_gives_the_same_step_as_before(self, strength: int) -> None:
        """The strength derives the step anew, so its formula was converted too."""
        try:
            config = AecParameterConfig()
            config.m_store(AecParamKeys.AEC_STRENGTH, float(strength), NodeConfigMode.BASIC)
            before = round(0.10 + 0.45 * strength / 100, 4)
            effective = ShadowWeightAdapter.c_StepLimit(config.m_get_settings().m_step_size)
            assert np.float32(effective) == np.float32(self.s_OldLimit(before))
        except Exception:
            raise
        finally:
            pass

    def test_the_default_sounds_as_before(self) -> None:
        """The old default and the value for a file without one are the same step."""
        try:
            former = SettingsSchemaConstants.LEGACY_ADVANCED_DEFAULTS[NodeIds.AEC][STEP]
            assert self.s_Upgraded({STEP: 0.45})[STEP] == former
            assert STEP not in self.s_Upgraded({})
        except Exception:
            raise
        finally:
            pass

    def test_a_value_is_converted_once(self) -> None:
        """A file of the current version and an unreadable value stay as they are."""
        try:
            current = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            assert self.s_Upgraded({STEP: 0.3}, current)[STEP] == 0.3
            assert self.s_Upgraded({STEP: "fast"})[STEP] == "fast"
        except Exception:
            raise
        finally:
            pass

    def test_every_setting_is_another_step(self) -> None:
        """No part of the range is dead."""
        try:
            settings = np.linspace(AecConstants.MIN_STEP_SIZE, AecConstants.MAX_STEP_SIZE, 40)
            limits = [ShadowWeightAdapter.c_StepLimit(float(value)) for value in settings]
            assert bool(np.all(np.diff(limits) > 0.0))
        except Exception:
            raise
        finally:
            pass

    def test_a_saved_file_is_converted_at_start_and_not_again(self, tmp_path: Path) -> None:
        """Two starts with the same folder."""
        try:
            repository = LocalJsonSettingsRepository(config_dir=tmp_path)
            old = {"schema_version": 9, "nodes": {"aec": {"params": {STEP: 0.3}}}}
            repository.m_get_settings_path().write_text(json.dumps(old), encoding="utf-8")
            for _ in range(2):
                store = PipelineStateStoreService(repository=repository)
                assert store.m_initialize().m_is_ok()
                nodes = store.m_get_document_snapshot().m_get_nodes()
                assert nodes["aec"].m_get_params()[STEP] == pytest.approx(0.495, abs=1e-9)
                assert store.m_flush_now().m_is_ok()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rate", [8000, 44100, 48000, 96000, 192000, "fast"])
    def test_another_internal_rate_becomes_48_khz(self, tmp_path: Path, rate: object) -> None:
        """The echo canceller is built for 48 kHz; nothing else of the file is lost."""
        try:
            repository = LocalJsonSettingsRepository(config_dir=tmp_path)
            old = {"schema_version": 9, "global": {"sample_rate": rate, "buffer_size": 256}}
            repository.m_get_settings_path().write_text(json.dumps(old), encoding="utf-8")
            store = PipelineStateStoreService(repository=repository)
            assert store.m_initialize().m_is_ok()
            settings = store.m_get_document_snapshot().m_get_global_settings()
            assert settings.m_get_sample_rate() == 48000
            assert settings.m_get_buffer_size().value == 256
        except Exception:
            raise
        finally:
            pass
