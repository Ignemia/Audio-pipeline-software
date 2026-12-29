"""The Python scanner reports every rule it carries, and leaves allowed forms alone."""

import re
from collections import Counter
from pathlib import Path

import pytest

from tests.architecture.standards_validator import (
    KnownBreaks,
    PythonStandardsScanner,
    StandardsConfig,
    StandardsRuleId,
    StandardsViolation,
    ViolationSeverity,
)

SHELL = '    """Doc."""\n    try:\n        return True\n    except Exception:\n        raise\n' + (
    "    finally:\n        pass\n"
)
CLASS_SOURCE = '"""Doc."""\n\n\nclass Probe:\n    """Doc."""\n'
TWO_CLASSES = f'{CLASS_SOURCE}\n\nclass Other:\n    """Doc."""\n'
METHOD_SHELL = "".join(f"    {line}\n" for line in SHELL.splitlines())


class TestPythonStandardsScanner:
    """One bad sample per rule, written into a temporary repository."""

    @staticmethod
    def c_Messages(tmp_path: Path, rel_path: str, source: str) -> list[str]:
        """Return the error messages for one file with this source."""
        try:
            target = tmp_path / rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(source, encoding="utf-8")
            if target.stem == target.parent.name:  # a class folder is a package
                (target.parent / "__init__.py").write_text('"""Doc."""\n', encoding="utf-8")
            found = PythonStandardsScanner(tmp_path).m_scan_file(target)
            return [one.m_message for one in found if one.m_is_error()]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_ClassFile(body: str, base: str = "", imports: str = "") -> str:
        """Return a valid module with the class Probe around one method body."""
        try:
            head = f'"""Doc."""\n\n{imports}\n\nclass Probe{base}:\n    """Doc."""\n\n'
            return head + body
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("statement", "named"),
        [
            ("self.badName = 1", "self.badName"),
            ("self._hidden = 1", "self._hidden"),
            ("fetch_fn = print", "fetch_fn"),
            ("self.m_wait_fn = print", "m_wait_fn"),
            ("Other.c_Internal()", "Other.c_Internal"),
        ],
    )
    def test_reports_names_inside_a_method(
        self, tmp_path: Path, statement: str, named: str
    ) -> None:
        """A wrong attribute, an fn name and a foreign helper are each reported once."""
        try:
            method = METHOD_SHELL.replace("return True", f"{statement}\n            return True")
            source = self.c_ClassFile(f"    def m_run(self) -> bool:\n{method}")
            found = self.c_Messages(tmp_path, "src/probe/probe.py", source)
            assert len(found) == 1
            assert f"'{named}'" in found[0]
        except Exception:
            raise
        finally:
            pass

    def test_reports_a_one_letter_import_and_an_fn_parameter(self, tmp_path: Path) -> None:
        """The alias at the top of the file and the parameter of a method are seen."""
        try:
            method = f"    def m_run(self, wait_fn: object) -> bool:\n{METHOD_SHELL}"
            source = self.c_ClassFile(method, imports="import json as J\nimport ast as tree")
            found = self.c_Messages(tmp_path, "src/probe/probe.py", source)
            assert [one.split("'")[1] for one in found] == ["J", "wait_fn"]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("rel_path", "named"),
        [
            ("src/probe/probe.py", ["m", "rf", "g", "kv"]),
            ("src/dsp_math/probe/probe.py", []),
            ("tests/probe/probe.py", []),
        ],
    )
    def test_reports_short_local_and_loop_names_in_the_code(
        self, tmp_path: Path, rel_path: str, named: list[str]
    ) -> None:
        """Opaque locals, loop and comprehension names are reported; maths and tests are free."""
        try:
            inside = (
                "m = 1\n            for rf in range(2):\n                _ = rf\n"
                "            ok = [g for g in ()]\n            with self as kv:\n"
                "                pass\n"
                "            for i, x in ():\n                y = i\n            return True"
            )
            method = METHOD_SHELL.replace("return True", inside)
            source = self.c_ClassFile(f"    def m_run(self) -> bool:\n{method}")
            found = self.c_Messages(tmp_path, rel_path, source)
            assert sorted(one.split("'")[1] for one in found) == sorted(named)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rel_path", ["src/probe/probe.py", "tests/probe/probe.py"])
    def test_reports_class_aliases_and_plain_dataclass_fields(
        self, tmp_path: Path, rel_path: str
    ) -> None:
        """A short second name of a class and a field without m_ fail everywhere."""
        try:
            source = (
                '"""Doc."""\n\nK = SomeKeys\nLONGER = SomeKeys\nID = "text"\n\n\n'
                '@dataclass(frozen=True)\nclass Probe:\n    """Doc."""\n\n'
                "    m_good: int = 0\n    bad: int = 0\n    SHARED: ClassVar[int] = 0\n"
            )
            found = self.c_Messages(tmp_path, rel_path, source)
            assert sorted(found) == [
                "Class alias 'K' must be a readable name",
                "Dataclass fields bad must use m_snake_case",
            ]
        except Exception:
            raise
        finally:
            pass

    def test_allows_good_names_and_own_helpers(self, tmp_path: Path) -> None:
        """m_ and __m_ attributes and the helpers of the class and its base pass."""
        try:
            allowed = (
                "self.m_value = self.__m_other = 1\n"
                "            Probe.c_Own()\n            Base.c_Inherited()\n"
                "            ctypes.c_int()\n            return True"
            )
            method = METHOD_SHELL.replace("return True", allowed)
            source = self.c_ClassFile(f"    def m_run(self) -> bool:\n{method}", "(Base)")
            assert self.c_Messages(tmp_path, "src/probe/probe.py", source) == []
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("base", "name", "is_allowed"),
        [
            ("(http.server.BaseHTTPRequestHandler)", "do_GET", True),
            ("(socket.SocketIO)", "readinto", True),
            ("", "do_GET", False),
            ("(socket.SocketIO)", "do_GET", False),
            ("(threading.Thread)", "tearDown", False),
        ],
    )
    def test_library_names_need_the_library_base(
        self, tmp_path: Path, base: str, name: str, is_allowed: bool
    ) -> None:
        """An override name is free only in a class that derives from its library class."""
        try:
            source = self.c_ClassFile(f"    def {name}(self) -> bool:\n{METHOD_SHELL}", base)
            found = self.c_Messages(tmp_path, "src/probe/probe.py", source)
            assert (found == []) is is_allowed
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("rel_path", "extra", "named"),
        [
            (
                "src/probe/probe.py",
                "class Mode(Enum):\n    ONE = 1\n",
                ["Enum 'Mode'", "Class 'Mode'"],
            ),
            ("src/probe/enums.py", "class Mode(TextEnum):\n    ONE = 1\n", ["Class 'Mode'"]),
            (
                "src/probe/enums.py",
                'class Mode(IntEnum):\n    """Doc."""\n\n    def is_one(self):\n        return 1\n',
                ["'is_one' must use m_", "'is_one' must declare", "'is_one' must begin", "try"],
            ),
        ],
    )
    def test_reports_enums_in_the_wrong_place_and_their_methods(
        self, tmp_path: Path, rel_path: str, extra: str, named: list[str]
    ) -> None:
        """An enum stays in enums.py, says what it is, and its methods follow every rule."""
        try:
            method = f"    def m_run(self) -> bool:\n{METHOD_SHELL}"
            is_enum_file = rel_path.endswith("enums.py")
            source = f'"""Doc."""\n\n{extra}' if is_enum_file else self.c_ClassFile(method) + extra
            found = self.c_Messages(tmp_path, rel_path, source)
            assert len(found) == len(named)
            for part in named:
                assert any(part in message for message in found), part
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("rel_path", "is_allowed"),
        [
            ("src/probe/probe.py", False),
            ("src/probe/__init__.py", False),
            ("src/probe/utils.py", True),
            ("src/probe/dsp.py", True),
            ("tests/probe/probe.py", True),
        ],
    )
    def test_reports_a_loose_function_where_no_function_belongs(
        self, tmp_path: Path, rel_path: str, is_allowed: bool
    ) -> None:
        """Only utils.py, dsp.py and tests hold functions outside a class."""
        try:
            loose = f'\n\ndef Probe_Run() -> bool:\n{SHELL}'
            is_class_file = rel_path.endswith("probe.py")
            source = CLASS_SOURCE + loose if is_class_file else '"""Doc."""\n' + loose
            found = self.c_Messages(tmp_path, rel_path, source)
            expected = ["Function 'Probe_Run' must stand in utils.py or dsp.py"]
            assert found == ([] if is_allowed else expected)
        except Exception:
            raise
        finally:
            pass

    def test_reports_a_class_folder_without_init(self, tmp_path: Path) -> None:
        """A class folder is a package."""
        try:
            target = tmp_path / "src" / "probe" / "probe.py"
            target.parent.mkdir(parents=True)
            target.write_text(CLASS_SOURCE, encoding="utf-8")
            found = PythonStandardsScanner(tmp_path).m_scan_file(target)
            assert [one.m_message for one in found] == ["Class folder probe needs an __init__.py"]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("opening", ["if FLAG:", "try:", "for one in ():", "with lock:"])
    def test_reports_definitions_inside_a_top_level_block(
        self, tmp_path: Path, opening: str
    ) -> None:
        """A function and a second class in a block follow the same rules as outside it."""
        try:
            closing = "except ImportError:\n    pass\n" if opening == "try:" else ""
            inside = (
                f"\n\n{opening}\n    class Other:\n        \"\"\"Doc.\"\"\"\n\n"
                f"    def lower_case():\n        return 1\n{closing}"
            )
            found = self.c_Messages(tmp_path, "src/probe/utils.py", '"""Doc."""' + inside)
            for part in (
                "utils.py must not hold classes",
                "'lower_case' must use Capital_Snake_Case",
                "'lower_case' must declare",
                "'lower_case' must begin with a docstring",
                "'lower_case': Missing try",
            ):
                assert any(part in message for message in found), (part, found)
        except Exception:
            raise
        finally:
            pass

    def test_reports_a_nested_function_without_the_shell(self, tmp_path: Path) -> None:
        """A helper inside a method wraps its work like the method does."""
        try:
            inside = (
                'def helper() -> bool:\n                """Doc."""\n'
                "                return True\n\n            return helper()"
            )
            method = METHOD_SHELL.replace("return True", inside)
            source = self.c_ClassFile(f"    def m_run(self) -> bool:\n{method}")
            found = self.c_Messages(tmp_path, "src/probe/probe.py", source)
            assert found == ["Nested function: Missing try...except...finally block"]
        except Exception:
            raise
        finally:
            pass

    def test_reports_what_stands_inside_a_method(self, tmp_path: Path) -> None:
        """A class, an untyped helper without docstring and a quoted None are reported."""
        try:
            inside = (
                "class Inner:\n                pass\n\n"
                "            def helper():\n                return 1\n\n"
                '            def told() -> "None":\n                """Doc."""\n\n'
                "            return True"
            )
            method = METHOD_SHELL.replace("return True", inside)
            source = self.c_ClassFile(f'    def m_run(self) -> "None":\n{method}')
            found = self.c_Messages(tmp_path, "src/probe/probe.py", source)
            assert sorted(found) == [
                "'m_run' must declare an explicit non-None return annotation",
                "Class 'Inner' must begin with a docstring",
                "Class 'Inner' must not stand inside a class or function",
                "Nested 'helper' must begin with a docstring",
                "Nested 'helper' must declare an explicit non-None return annotation",
                "Nested 'told' must declare an explicit non-None return annotation",
                "Nested function: Missing try...except...finally block",
                "Nested function: Missing try...except...finally block",
            ]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("body", "problem"),
        [
            ("{doc}{work}{shell}", "before the try block"),
            ("{doc}{shell}{work}", "after the try block"),
            ("{doc}{empty}", "not only pass"),
            ("{doc}{swallowed}", "not only pass"),
            ("{doc}{work}", "Missing try"),
            ("{doc}{unhandled}", "missing except"),
            ("{doc}{unfinished}", "missing finally"),
            ("{doc}{unfinished}        finally:\n            return False\n", "inside finally"),
            ("{doc}        result: bool = False\n        count = 1\n{shell}", ""),
            ("{doc}        result = self.m_run()\n{shell}", "inside the try block"),
            ("{doc}        result = [0, len(self.m_all)]\n{shell}", "inside the try block"),
            ("{doc}        seen = list(self.m_all)\n{shell}", "inside the try block"),
            ("{doc}        seen: set[str] = set()\n        out = ctypes.c_void_p()\n{shell}", ""),
        ],
    )
    def test_reports_work_outside_the_try_block(
        self, tmp_path: Path, body: str, problem: str
    ) -> None:
        """All the work stands inside try; only start values come before it, nothing after it."""
        try:
            doc, shell = METHOD_SHELL.split("\n", 1)
            unfinished = shell[: shell.index("        finally:")]
            empty = shell.replace("return True", "pass")
            source = body.format(
                doc=f"{doc}\n",
                shell=shell,
                work="        self.m_run()\n",
                empty=empty,
                swallowed=shell.replace("raise", "pass"),
                unfinished=unfinished,
                unhandled=re.sub(r"(?s) {8}except.*(?= {8}finally)", "", shell),
            )
            method = f"    def m_run(self) -> bool:\n{source}"
            found = self.c_Messages(tmp_path, "src/probe/probe.py", self.c_ClassFile(method))
            assert len(found) == bool(problem)
            assert all(problem in message for message in found)
        except Exception:
            raise
        finally:
            pass

    def test_reports_a_module_and_a_class_without_docstring(self, tmp_path: Path) -> None:
        """An empty package file and a bare class are reported."""
        try:
            assert self.c_Messages(tmp_path, "src/probe/__init__.py", "") == [
                "Module must begin with a docstring"
            ]
            source = '"""Doc."""\n\n\nclass Probe:\n    VALUE = 1\n'
            assert self.c_Messages(tmp_path, "src/probe/probe.py", source) == [
                "Class 'Probe' must begin with a docstring"
            ]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("rel_path", "source", "rule"),
        [
            ("src/probe/__init__.py", CLASS_SOURCE, StandardsRuleId.ONE_CLASS_PER_FILE),
            ("src/probe/enums.py", CLASS_SOURCE, StandardsRuleId.ONE_CLASS_PER_FILE),
            ("src/probe/utils.py", CLASS_SOURCE, StandardsRuleId.ONE_CLASS_PER_FILE),
            ("src/probe/probe.py", TWO_CLASSES, StandardsRuleId.ONE_CLASS_PER_FILE),
            ("src/probe/probe.py", '"""Doc."""\n', StandardsRuleId.ONE_CLASS_PER_FILE),
            ("tests/test_probe.py", TWO_CLASSES, StandardsRuleId.ONE_CLASS_PER_FILE),
            ("src/probe/other.py", CLASS_SOURCE, StandardsRuleId.DIR_PER_CLASS),
            ("src/other/probe.py", CLASS_SOURCE, StandardsRuleId.DIR_PER_CLASS),
            (
                "src/probe/utils.py",
                f'"""Doc."""\n\n\ndef lower_case() -> bool:\n{SHELL}',
                StandardsRuleId.NAMING_CONVENTION,
            ),
            ("src/probe/utils.py", '"""Doc."""\ndef (:\n', StandardsRuleId.CONTROL_FLOW),
        ],
    )
    def test_reports_the_layout_of_files(
        self, tmp_path: Path, rel_path: str, source: str, rule: StandardsRuleId
    ) -> None:
        """Every kind of file refuses classes and names that do not belong there."""
        try:
            target = tmp_path / rel_path
            target.parent.mkdir(parents=True)
            target.write_text(source, encoding="utf-8")
            found = PythonStandardsScanner(tmp_path).m_scan_file(target)
            assert [one.m_rule for one in found] == [rule]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("decorator", "name", "is_allowed"),
        [
            ("staticmethod", "s_Make", True),
            ("staticmethod", "c_Make", True),
            ("staticmethod", "m_make", False),
            ("classmethod", "c_Make", True),
            ("classmethod", "s_Make", True),
            ("classmethod", "m_make", False),
            ("property", "m_value", True),
            ("property", "value", False),
        ],
    )
    def test_reports_method_names_that_do_not_fit_their_kind(
        self, tmp_path: Path, decorator: str, name: str, is_allowed: bool
    ) -> None:
        """s_ and c_ belong to static and class methods and m_ to the others."""
        try:
            source = self.c_ClassFile(
                f"    @{decorator}\n    def {name}(self) -> bool:\n{METHOD_SHELL}"
            )
            found = self.c_Messages(tmp_path, "src/probe/probe.py", source)
            assert (found == []) is is_allowed
        except Exception:
            raise
        finally:
            pass

    def test_reports_long_files(self, tmp_path: Path) -> None:
        """One line over the soft target is a hint, one over the hard limit an error."""
        try:
            hard, soft = StandardsConfig.HARD_PY_LINES, StandardsConfig.SOFT_PY_LINES
            target = tmp_path / "utils.py"
            results = []
            for count in (soft, soft + 1, hard, hard + 1):
                target.write_text('"""Doc."""\n' + "\n" * (count - 1), encoding="utf-8")
                found = PythonStandardsScanner(tmp_path).m_scan_file(target)
                results.append([(one.m_rule, one.m_is_error()) for one in found])
            rule = StandardsRuleId.LINE_LIMIT
            assert results == [[], [(rule, False)], [(rule, False)], [(rule, True)]]
        except Exception:
            raise
        finally:
            pass

    def test_checking_nothing_is_no_pass(self, tmp_path: Path) -> None:
        """A root that is gone or empty and a file that cannot be read stop the scan."""
        try:
            scanner = PythonStandardsScanner(tmp_path)
            (tmp_path / "empty").mkdir()
            (tmp_path / "latin.py").write_bytes(b'"""\xe9"""\n')
            for root in ("gone", "gone.py", "empty", "latin.py"):
                with pytest.raises(RuntimeError, match="Root scan failed"):
                    scanner.m_scan_roots((root,))
        except Exception:
            raise
        finally:
            pass

    def test_known_breaks_only_shrink(self) -> None:
        """A new break and one more of a listed break fail, and so does a repaired entry."""
        try:
            break_found = StandardsViolation(
                StandardsRuleId.NAMING_CONVENTION, ViolationSeverity.ERROR, "a.py", 3, "bad"
            )
            listed = Counter({("a.py", "bad"): 1})
            assert KnownBreaks.s_FindProblems([break_found], listed) == []
            assert len(KnownBreaks.s_FindProblems([break_found] * 2, listed)) == 2
            assert len(KnownBreaks.s_FindProblems([break_found], Counter())) == 1
            assert "0 times, not 1" in KnownBreaks.s_FindProblems([], listed)[0]
        except Exception:
            raise
        finally:
            pass
