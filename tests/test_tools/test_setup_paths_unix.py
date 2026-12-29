"""setup.sh asks, installs with the package manager, lists or uses Docker; all with stand-ins."""

import re
import shutil
import socket
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.support.unix_setup_checkout import UnixSetupCheckout, unix_setup_checkout

GOOD_NODE = {"nodejs": "22.19.0"}
APT = ("apt-get", "Debian 14", {"python3": "3.13.5-1", "libportaudio2": "19.6", **GOOD_NODE})
# manager, system, what it offers, the installation that follows
MANAGERS = (
    (
        *APT,
        "apt-get install -y --no-install-recommends python3 python3-venv nodejs npm libportaudio2",
    ),
    (
        "dnf",
        "Fedora 45",
        {"python3": "3.15.0", "python3.13": "3.13.9", "portaudio": "19.7", **GOOD_NODE},
        "dnf install -y python3.13 nodejs npm portaudio",
    ),
    (
        "pacman",
        "Arch Linux",
        {"python": "3.14.2", "nodejs": "25.2.1", "portaudio": "19.7"},
        "pacman -S --needed --noconfirm python nodejs npm portaudio",
    ),
    (
        "zypper",
        "openSUSE Tumbleweed",
        {"python313": "3.13.9", "nodejs22": "22.21.0", "libportaudio2": "19.7"},
        "zypper --non-interactive install --no-recommends python313 nodejs22 npm22 libportaudio2",
    ),
    (
        "apk",
        "Alpine Linux 3.23",
        {"python3": "3.12.12", "nodejs": "24.11.1", "portaudio": "19.7"},
        "apk add python3 nodejs npm portaudio",
    ),
)
SOURCES = """Source #1
\tName: alsa_output.speakers.monitor
\tDescription: Monitor of Speakers
Source #2
\tName: alsa_input.usb-Desk-00.mono
\tDescription: Desk Microphone: USB
Source #3
\tName: alsa_input.webcam
\tDescription: Webcam
"""
# Answers only the user of the desktop, and only for the socket that the container gets.
PACTL = """[ "$FAKE_UID" != 0 ] || exit 1
[ "$PULSE_SERVER" = "unix:$XDG_RUNTIME_DIR/pulse/native" ] || exit 1
cat "$XDG_RUNTIME_DIR/$2"
"""
SINKS = """Sink #1
\tName: alsa_output.speakers
\tDescription: Speakers
Sink #2
\tName: voice_cable
\tDescription: VoiceCable
"""


@pytest.mark.skipif(sys.platform == "win32", reason="setup.sh is the Linux and macOS script")
class TestSetupPathsUnix:
    """The script ends at the .venv, which the stand-in Python does not make."""

    @pytest.fixture
    def m_checkout(self, tmp_path: Path) -> UnixSetupCheckout:
        """A Linux computer without Python, Node.js, PortAudio and package manager."""
        try:
            return UnixSetupCheckout(tmp_path)
        except Exception:
            raise
        finally:
            pass

    @pytest.fixture
    def m_runtime_dir(self) -> Iterator[Path]:
        """A runtime folder with the socket of a sound server; its path must be short."""
        folder = Path(tempfile.mkdtemp(prefix="sv"))
        try:
            (folder / "pulse").mkdir()
            if sys.platform != "win32":
                with socket.socket(socket.AF_UNIX) as server:
                    server.bind(str(folder / "pulse" / "native"))
                    yield folder
        except Exception:
            raise
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    @pytest.mark.parametrize(("manager", "system", "versions", "command"), MANAGERS)
    def test_only_the_package_manager_runs_as_root(
        self,
        m_checkout: UnixSetupCheckout,
        manager: str,
        system: str,
        versions: dict[str, str],
        command: str,
    ) -> None:
        """One overview, one installation, no question; the checkout is the user's."""
        try:
            m_checkout.m_add_manager(manager, system, versions)
            m_checkout.m_as_sudo()
            _, output = m_checkout.m_setup("--install", "--dev")
            calls = m_checkout.m_get_calls(manager, "sudo", "python3")
            changes = [
                call for call in calls if " install" in call or " add " in call or "-S " in call
            ]
            assert changes == [f"root: {command}"], output
            assert f"Installing with {manager} on {system}: " in output
            after = calls[calls.index(changes[0]) + 1 :]
            assert any(
                re.search(r"sudo -u max -H sh .*setup\.sh --dev --packages-done$", c) for c in after
            )
            venv = [call for call in calls if "-m venv" in call]
            assert venv and all(call.startswith("user: ") for call in venv), calls
            assert ("Alpine Linux, so setup cannot finish" in output) == (manager == "apk")
        except Exception:
            raise
        finally:
            pass

    def test_without_root_both_ways_are_named(self, m_checkout: UnixSetupCheckout) -> None:
        """Nothing is installed; a real terminal and the answer "i" end the same way."""
        try:
            m_checkout.m_add_manager(*APT)
            for options, answers in ((["--install"], None), ([], "x\ni\n")):
                code, output = m_checkout.m_setup(*options, answers=answers)
                assert code == 1
                assert "sudo ./setup.sh --install" in output and "./setup.sh --manual" in output
                assert "Node.js 22.18 or later (not found)" in output
                assert m_checkout.m_get_calls("apt-get", "sudo") == []
        except Exception:
            raise
        finally:
            pass

    def test_versions_that_do_not_fit_are_not_installed(
        self, m_checkout: UnixSetupCheckout
    ) -> None:
        """Too old and too new: the manual way instead, and no other package source."""
        try:
            m_checkout.m_add_manager(
                "apt-get",
                "Ubuntu 22.04",
                {"python3": "3.10.6-1", "nodejs": "12.22.9~dfsg", "libportaudio2": "19.6"},
            )
            m_checkout.m_as_sudo()
            code, output = m_checkout.m_setup("--install")
            assert code == 1
            installed = [c for c in m_checkout.m_get_calls("apt-get") if " install " in c]
            assert len(installed) == 1 and installed[0].endswith(" libportaudio2")
            assert "Ubuntu 22.04 offers 3.10.6-1" in output and "offers 12.22.9~dfsg" in output
            assert "https://www.python.org/downloads/" in output
            assert "https://nodejs.org/en/download" in output
        except Exception:
            raise
        finally:
            pass

    def test_homebrew_never_runs_as_root(self, m_checkout: UnixSetupCheckout) -> None:
        """On a Mac there is no sudo, and PortAudio comes with the Python package."""
        try:
            versions = {"python@3.13": "3.13.9", "node": "25.2.1"}
            m_checkout.m_add_manager("brew", "unused", versions)
            m_checkout.m_environment["FAKE_SYSTEM"] = "Darwin"
            _, output = m_checkout.m_setup("--install")
            calls = m_checkout.m_get_calls("brew", "sudo")
            assert "user: brew install python@3.13 node" in calls, output
            assert not [call for call in calls if "sudo" in call]
            for name in ("python3", "node", "npm"):
                (m_checkout.m_tools / name).unlink()
            m_checkout.m_as_sudo()
            code, output = m_checkout.m_setup("--install")
            assert code == 1 and "Homebrew must not run as root" in output
            assert len(m_checkout.m_get_calls("brew")) == len(calls)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("system", "kernel", "machine", "is_enough"),
        [
            ("Darwin", "25.1.0", "arm64", True),
            ("Darwin", "22.6.0", "arm64", False),  # macOS 13
            ("Darwin", "25.1.0", "x86_64", False),
            ("Linux", "6.8.0-generic", "x86_64", True),
        ],
    )
    def test_an_older_mac_needs_an_older_python(
        self, m_checkout: UnixSetupCheckout, system: str, kernel: str, machine: str, is_enough: bool
    ) -> None:
        """onnxruntime has nothing for Python 3.14 there, and pip would end with an error."""
        try:
            m_checkout.m_add_python("3.14")
            m_checkout.m_environment.update(
                {"FAKE_SYSTEM": system, "FAKE_KERNEL": kernel, "FAKE_MACHINE": machine}
            )
            _code, output = m_checkout.m_setup("--manual")
            assert ("Python 3.12-3.13 (64-bit) (found: 3.14)" in output) is not is_enough, output
        except Exception:
            raise
        finally:
            pass

    def test_the_list_names_only_what_is_missing(self, m_checkout: UnixSetupCheckout) -> None:
        """A supported Python is not listed; "m" in the menu shows the same list."""
        try:
            m_checkout.m_add_manager(*APT)
            m_checkout.m_add_python("3.12")
            for options, answers in ((["--manual"], None), ([], "m\n")):
                code, output = m_checkout.m_setup(*options, answers=answers)
                assert code == 1
                assert "https://nodejs.org/en/download" in output
                assert "package libportaudio2" in output and "python.org" not in output
        except Exception:
            raise
        finally:
            pass

    def test_nobody_is_asked_without_a_terminal(self, m_checkout: UnixSetupCheckout) -> None:
        """In CI not even with one."""
        try:
            code, output = m_checkout.m_setup()
            assert code == 1 and "How do you want" not in output and "--manual" in output
            m_checkout.m_environment["CI"] = "true"
            code, output = m_checkout.m_setup(answers="i\n")
            assert code == 1 and "How do you want" not in output
            del m_checkout.m_environment["CI"]
            code, output = m_checkout.m_setup(answers="q\n")
            assert code == 1 and "nothing was changed" in output
        except Exception:
            raise
        finally:
            pass

    def test_an_unanswered_question_fails_the_test(
        self, m_checkout: UnixSetupCheckout, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A setup that asks more than the test answers ends at the limit, with its output."""
        try:
            monkeypatch.setattr(unix_setup_checkout, "SETUP_TIMEOUT_S", 3)
            with pytest.raises(TimeoutError, match="How do you want"):
                m_checkout.m_setup(answers="")
        except Exception:
            raise
        finally:
            pass

    def test_plain_setup_with_sudo_goes_on_as_the_user(self, m_checkout: UnixSetupCheckout) -> None:
        """Otherwise the .venv would belong to root."""
        try:
            m_checkout.m_add_python("3.12")
            m_checkout.m_as_sudo()
            m_checkout.m_setup("--rebuild")
            calls = m_checkout.m_get_calls("python3", "sudo")
            assert re.search(r"sudo -u max -H sh .*setup\.sh --rebuild$", calls[0])
            assert all(call.startswith("user: ") for call in calls[1:])
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("with_sudo", [False, True])
    def test_docker_gets_the_chosen_devices(
        self, m_checkout: UnixSetupCheckout, m_runtime_dir: Path, with_sudo: bool
    ) -> None:
        """The desk microphone, no ANC microphone, the cable; wrong numbers are asked again."""
        try:
            m_checkout.m_add_tool("docker", 'echo "user: docker $*" >> "$FAKE_LOG"\n')
            for kind, listing in (("sources", SOURCES), ("sinks", SINKS)):
                (m_runtime_dir / kind).write_text(listing, encoding="utf-8")
            m_checkout.m_add_tool("pactl", PACTL)
            m_checkout.m_environment["XDG_RUNTIME_DIR"] = str(m_runtime_dir)
            m_checkout.m_environment["PULSE_SERVER"] = "unix:/another/server"
            if with_sudo:
                m_checkout.m_as_sudo()
                fixed = 'RUNTIME_DIR="/run/user/$USER_NUMBER"'
                script = m_checkout.m_root / "setup_parts" / "setup_docker.sh"
                text = script.read_text(encoding="utf-8")
                assert fixed in text
                script.write_text(
                    text.replace(fixed, f'RUNTIME_DIR="{m_runtime_dir}"'), encoding="utf-8"
                )
                m_checkout.m_add_tool("chown", 'echo "root: chown $*" >> "$FAKE_LOG"\n')
            code, output = m_checkout.m_setup("--docker", answers="9\n1\n\n2\n")
            assert code == 0, output
            assert "1 Desk Microphone: USB 2 Webcam" in output, "no monitor of an output"
            assert "ANC filters do not work yet" in output
            override = (m_checkout.m_root / "docker-compose.override.yml").read_text(
                encoding="utf-8"
            )
            assert 'SIMPLY_VOICE_MICROPHONE: "alsa_input.usb-Desk-00.mono"' in override
            assert 'SIMPLY_VOICE_ANC_MICROPHONE: ""' in override
            assert 'SIMPLY_VOICE_VIRTUAL_CABLE: "voice_cable"' in override
            assert f'source: "{m_runtime_dir}/pulse"' in override
            # both build the same image: one without the number would put the default back
            assert re.findall(r"^  (\S+):|SIMPLY_VOICE_UID: \"(\d+)\"", override, re.MULTILINE) == [
                ("app-test-env", ""), ("", "1000"), ("app", ""), ("", "1000"),
            ]  # fmt: skip
            steps = [
                c.split("compose ")[1] for c in m_checkout.m_get_calls("docker") if "compose" in c
            ]
            assert [step.split()[0] for step in steps if step != "version"] == [
                "build", "stop", "run", "run", "run", "up",
            ]  # fmt: skip
            owners = [step for step in steps if " chown " in step]
            assert [step.split(" -R ")[0].split()[-1] for step in owners] == [
                "app", "app-test-env",
            ]  # fmt: skip
            assert owners[0].endswith(" /app/debug_probes"), "or the app writes no error log"
            assert steps.index(owners[-1]) < steps.index(next(s for s in steps if "store_" in s))
            assert "docker compose stop app" in output and "http://127.0.0.1:8765/" in output
            assert (m_checkout.m_root / "debug_probes").is_dir()
            assert bool(m_checkout.m_get_calls("chown")) == with_sudo
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("changes", "facts", "words"),
        [
            ({"FAKE_SYSTEM": "Darwin"}, "", "Docker cannot reach the microphone"),
            ({"FAKE_KERNEL": "6.6-microsoft-standard-WSL2"}, "", "only the default microphone"),
            ({}, "Docker Desktop", "cannot use the sound server"),
        ],
    )
    def test_where_docker_has_no_sound_devices_the_limits_are_told(
        self, m_checkout: UnixSetupCheckout, changes: dict[str, str], facts: str, words: str
    ) -> None:
        """Nothing is built, and the installation is recommended."""
        try:
            m_checkout.m_add_tool("docker", f'[ "$2" = --format ] && echo "{facts}"\nexit 0\n')
            m_checkout.m_environment.update(changes)
            m_checkout.m_environment["RESONANT_HTTP_PORT"] = "9001"  # the old name still counts
            code, output = m_checkout.m_setup("--docker")
            assert "http://127.0.0.1:9001/" in output
            assert code == 0 and words in output, output
            assert "Recommended instead" in output and "docker compose stop app" in output
            assert not (m_checkout.m_root / "docker-compose.override.yml").exists()
        except Exception:
            raise
        finally:
            pass

    def test_docker_problems_have_a_way_out(
        self, m_checkout: UnixSetupCheckout, m_runtime_dir: Path
    ) -> None:
        """No Docker, no terminal, no sound server, and an override file of the user."""
        try:
            assert "Docker does not answer" in m_checkout.m_setup("--docker")[1]
            m_checkout.m_add_tool("docker", "")
            assert "needs a terminal" in m_checkout.m_setup("--docker")[1]
            m_checkout.m_environment["XDG_RUNTIME_DIR"] = str(m_checkout.m_root)
            assert "no PulseAudio or PipeWire" in m_checkout.m_setup("--docker", answers="")[1]
            m_checkout.m_environment["XDG_RUNTIME_DIR"] = str(m_runtime_dir)
            m_checkout.m_add_tool("pactl", "printf 'Name: mic\\nDescription: Mic\\n'\n")
            own = m_checkout.m_root / "docker-compose.override.yml"
            own.write_text("services: {}\n", encoding="utf-8")
            code, output = m_checkout.m_setup("--docker", answers="1\n\n\n")
            assert code == 1 and "a file of your own" in output
            assert own.read_text(encoding="utf-8") == "services: {}\n"
        except Exception:
            raise
        finally:
            pass
