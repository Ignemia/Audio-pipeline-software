"""Integration test verifying default app settings are accepted by every node CLI."""

import json
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

from src.config import DefaultSettingsFactory
from src.dsp_cli import CliExitCode, NodeCliRunner
from src.dsp_core import NodeIds
from tests.integration.integration_constants import IntegrationConstants
from tests.support import SampleAudio

pytestmark = pytest.mark.integration


class TestAppSettingsAcceptedByCli:
    """The settings structure the app persists is accepted by every node's CLI."""

    def test_default_app_settings_run_every_node(self, tmp_path: Path) -> None:
        """Verify default serialized node settings execute cleanly in NodeCliRunner."""
        try:
            nodes = DefaultSettingsFactory.s_CreateDefaultNodes()
            app = tmp_path / "settings.json"
            app.write_text(
                json.dumps(
                    {
                        "schema_version": 3,
                        "nodes": {nid: model.m_to_dict() for nid, model in nodes.items()},
                    }
                )
            )
            wav = SampleAudio.s_WriteWav(
                tmp_path / "in.wav", SampleAudio.s_Seconds(0.5, IntegrationConstants.OFFSET_S)
            )
            ref = SampleAudio.s_WriteWav(
                tmp_path / "ref.wav",
                SampleAudio.s_Seconds(0.5, IntegrationConstants.REF_OFFSET_S),
            )
            for node_id, node_class, keys in IntegrationConstants.NODE_FLAGS:
                out = tmp_path / f"{node_id}.wav"
                args = ["-i", str(wav), "-o", str(out), "-p", str(app)]
                if node_id == NodeIds.AEC:
                    args += ["-r", str(ref)]
                assert NodeCliRunner.s_Run(node_class, args, keys) == CliExitCode.OK.value, node_id
                _, data = wavfile.read(str(out))
                assert np.isfinite(data).all()
        except Exception:
            raise
        finally:
            pass
