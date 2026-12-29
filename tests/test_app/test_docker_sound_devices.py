"""The devices chosen with "setup.sh --docker" reach the settings and the sound configuration."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from src.config import LocalJsonSettingsRepository, StorageConstants, UserSettingsDocument

ROOT = Path(__file__).resolve().parents[2]
SCRIPT_TIMEOUT_S = 90
MICROPHONE = "SIMPLY_VOICE_MICROPHONE"
CABLE = "SIMPLY_VOICE_VIRTUAL_CABLE"


class TestDockerSoundDevices:
    """docker/store_devices.py and docker/entrypoint.sh, without Docker."""

    @staticmethod
    def c_Store(folder: Path, chosen: dict[str, str]) -> UserSettingsDocument:
        """Run the script on a settings folder and return the settings it left."""
        try:
            code = (
                "import runpy, sys; "
                f"script = runpy.run_path({str(ROOT / 'docker' / 'store_devices.py')!r}); "
                "sys.exit(script['Store_Devices'](sys.argv[1]))"
            )
            done = subprocess.run(
                [sys.executable, "-c", code, str(folder)],
                cwd=ROOT,
                env={**os.environ, MICROPHONE: "", CABLE: "", **chosen},
                capture_output=True,
                text=True,
                timeout=SCRIPT_TIMEOUT_S,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
            assert done.returncode == 0, done.stdout + done.stderr
            outcome = LocalJsonSettingsRepository(folder).m_load().m_get_data()
            assert outcome is not None and (folder / "settings.json").is_file()
            return outcome.m_get_document()
        except Exception:
            raise
        finally:
            pass

    def test_the_choice_is_saved_and_the_rest_stays(self, tmp_path: Path) -> None:
        """A second run without a cable takes it away again and keeps a changed buffer size."""
        try:
            chosen = {MICROPHONE: "alsa_input.desk", CABLE: "voice_cable"}
            first = self.c_Store(tmp_path, chosen).m_get_global_settings()
            assert first.m_get_input_device_name() == "microphone"
            assert first.m_get_output_routing().m_get_master_output_device() == "virtual_cable"
            repository = LocalJsonSettingsRepository(tmp_path)
            outcome = repository.m_load().m_get_data()
            assert outcome is not None
            changed = first.m_with_updates({"buffer_size": 1024}).m_get_data()
            assert changed is not None
            document = outcome.m_get_document().m_with_updates(global_settings=changed)
            assert repository.m_save(document).m_is_ok()
            last = self.c_Store(tmp_path, {MICROPHONE: "alsa_input.desk"}).m_get_global_settings()
            assert last.m_get_output_routing().m_get_master_output_device() == ""
            assert last.m_to_dict()["buffer_size"] == 1024
        except Exception:
            raise
        finally:
            pass

    def test_both_files_use_the_same_names(self) -> None:
        """The settings name a device that the entrypoint has made."""
        try:
            script = (ROOT / "docker/store_devices.py").read_text(encoding="utf-8")
            entrypoint = (ROOT / "docker/entrypoint.sh").read_text(encoding="utf-8")
            pairs = re.findall(r'\("(SIMPLY_VOICE_\w+)", [\w.]+, "(\w+)"\)', script)
            assert len(pairs) == 2
            for variable, name in pairs:
                assert re.search(rf'add_device {name} \w+ "\$\{{{variable}:-\}}"', entrypoint)
        except Exception:
            raise
        finally:
            pass

    def test_every_docker_file_uses_the_settings_folder_of_the_image(self) -> None:
        """The choice is saved where the app reads it, on the volume that keeps it."""
        try:
            image = (ROOT / "Dockerfile").read_text(encoding="utf-8")
            folders = re.findall(rf"(?m)^ENV {StorageConstants.ENV_CONFIG_DIR}=(\S+)$", image)
            assert len(folders) == 1
            entrypoint = (ROOT / "docker/entrypoint.sh").read_text(encoding="utf-8")
            assert f'--config-dir "${StorageConstants.ENV_CONFIG_DIR}"' in entrypoint
            script = (ROOT / "docker/store_devices.py").read_text(encoding="utf-8")
            assert "Store_Devices(os.environ[StorageConstants.ENV_CONFIG_DIR])" in script
            compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
            assert re.findall(r"- resonant-config[\w-]*:(\S+)", compose) == folders * 2
            setup = (ROOT / "setup_parts/setup_docker.sh").read_text(encoding="utf-8")
            assert re.findall(r'(?m)^ +folders="(\S+) /app/assets/models"$', setup) == folders
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.skipif(sys.platform == "win32", reason="the entrypoint runs in the Linux image")
    def test_the_entrypoint_names_only_the_chosen_devices(self, tmp_path: Path) -> None:
        """Without a sound server nothing is written, also not for a chosen device."""
        try:
            python = tmp_path / "python"
            python.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            python.chmod(0o755)
            environment = {
                "PATH": f"{tmp_path}:{os.environ['PATH']}",
                "HOME": str(tmp_path),
                "SIMPLY_VOICE_CONTAINER_PORT": "1",
                StorageConstants.ENV_CONFIG_DIR: str(tmp_path),
                MICROPHONE: "alsa_input.desk",
            }
            sound = tmp_path / ".asoundrc"
            command = [shutil.which("sh") or "sh", str(ROOT / "docker" / "entrypoint.sh")]
            for server in ({}, {"PULSE_SERVER": "unix:/none"}):
                subprocess.run(
                    command, env={**environment, **server}, timeout=SCRIPT_TIMEOUT_S, check=True
                )
                assert sound.exists() == bool(server)
            text = sound.read_text(encoding="utf-8")
            assert re.findall(r"pcm\.(\w+) \{", text)[-1:] == ["microphone"]
            assert 'capture.pcm { type pulse device "alsa_input.desk" }' in text
            assert "virtual_cable" not in text and "playback.pcm" not in text
        except Exception:
            raise
        finally:
            pass
