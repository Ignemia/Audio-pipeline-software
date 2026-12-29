"""Architecture test: a finished plan names classes, methods and tests that stand in the code."""

import json
from pathlib import Path

from tools.docs_extractor import ExtractorConstants, PlanDataValidator, PlanNameChecker


class TestPlanNames:
    """The name check finds what a plan calls differently than the code does."""

    MODULE: str = "src/audio/mixer/mixer.py"
    TEST_FILE: str = "tests/test_mixer.py"
    PLAN_FILE: str = "plans/m01.json"

    def m_write_code(self, root: Path) -> bool:
        """Write a class with a base in another file, and a test file."""
        try:
            files = {
                self.MODULE: "class Mixer(IMixer[int]):\n    def m_mix(self): ...\n",
                "src/audio/i_mixer/i_mixer.py": "class IMixer:\n    def m_stop(self): ...\n",
                self.TEST_FILE: "class TestMixer:\n    def test_mixes(self): ...\n",
            }
            for name, text in files.items():
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text, encoding="utf-8")
            return True
        except Exception:
            raise
        finally:
            pass

    def m_plan(self, methods: list[str], tests: list[str], module: str = MODULE) -> dict:
        """Return a finished plan of the class with these methods and written tests."""
        try:
            return {
                "schema": 1,
                "milestone_id": "m01",
                "task_id": "1-001",
                "version": "1.0",
                "status": "done",
                "title": "Mixer",
                "summary": "",
                "source_md": self.TEST_FILE,
                "research": [],
                "classes": [
                    {
                        "name": "Mixer",
                        "stereotype": "class",
                        "change": "new",
                        "layer": "audio",
                        "module": module,
                        "doc": "",
                        "attributes": [],
                        "methods": [
                            {"name": name, "signature": "()", "doc": ""} for name in methods
                        ],
                    }
                ],
                "relations": [],
                "sequences": [],
                "steps": [],
                "tests": [
                    {
                        "id": f"T-{number}",
                        "file": self.TEST_FILE,
                        "name": name,
                        "verifies": "",
                        "threshold": "",
                        "status": "written",
                    }
                    for number, name in enumerate(tests)
                ],
                "decisions": [],
            }
        except Exception:
            raise
        finally:
            pass

    def test_names_of_the_class_and_its_base_are_known(self, tmp_path: Path) -> None:
        """A method may stand in the class or in a base class of another file."""
        try:
            assert self.m_write_code(tmp_path)
            plan = self.m_plan(["m_mix", "m_stop"], ["test_mixes"])
            assert PlanNameChecker(tmp_path).m_check(plan) == []
        except Exception:
            raise
        finally:
            pass

    def test_every_name_that_is_gone_is_reported(self, tmp_path: Path) -> None:
        """A method, a test, a class and a file that do not exist are named each."""
        try:
            assert self.m_write_code(tmp_path)
            checker = PlanNameChecker(tmp_path)
            assert checker.m_check(self.m_plan(["m_gone"], ["TestMixer"])) == [
                "class 'Mixer' has no method 'm_gone'",
                f"test 'T-0': no 'TestMixer' in '{self.TEST_FILE}'",
            ]
            moved = checker.m_check(self.m_plan([], [], "src/audio/i_mixer/i_mixer.py"))
            assert moved == ["class 'Mixer' is not in 'src/audio/i_mixer/i_mixer.py'"]
            missing = checker.m_check(self.m_plan([], [], "src/mixer.py"))
            assert missing == ["class 'Mixer': file 'src/mixer.py' does not exist"]
        except Exception:
            raise
        finally:
            pass

    def test_only_a_finished_plan_must_name_what_is_in_the_code(self, tmp_path: Path) -> None:
        """Old names are an error once the plan is done; before that the code is still to come."""
        try:
            assert self.m_write_code(tmp_path)
            deck = tmp_path / ExtractorConstants.DECK_DATA_REL
            (deck / "plans").mkdir(parents=True)
            index = {"schema": 1, "plans": [{"milestone_id": "m01", "file": self.PLAN_FILE}]}
            (deck / "plans" / "index.json").write_text(json.dumps(index), encoding="utf-8")
            outcomes = []
            for method, status in (("m_gone", "done"), ("m_mix", "done"), ("m_gone", "plan")):
                text = json.dumps(self.m_plan([method], ["test_mixes"]) | {"status": status})
                (deck / self.PLAN_FILE).write_text(text, encoding="utf-8")
                outcomes.append(PlanDataValidator(tmp_path).m_validate_all().m_get_data())
            gone = f"{self.PLAN_FILE}: class 'Mixer' has no method 'm_gone'"
            assert outcomes == [[gone], [], []]
        except Exception:
            raise
        finally:
            pass
