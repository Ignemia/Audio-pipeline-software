"""Automated coding standards enforcement test suite."""

from tests.architecture.standards_validator import (
    FrontendStandardsScanner,
    KnownBreaks,
    PythonStandardsScanner,
    StandardsConfig,
)


class TestCodeStandards:
    """Enforces directory, naming, return-type, line-limit, and control-flow standards."""

    def test_python_standards_strict_roots(self) -> None:
        """Verify all strict Python roots pass with zero standard errors."""
        try:
            scanner = PythonStandardsScanner()
            violations = scanner.m_scan_roots(StandardsConfig.s_GetStrictPythonRoots())
            # Files over the soft target do not fail; `pytest -rP` shows the list.
            print("\n".join(one.m_format() for one in violations if not one.m_is_error()))
            problems = KnownBreaks.s_FindProblems(violations, KnownBreaks.s_Read())
            assert problems == [], "\n".join(problems)
        except Exception:
            raise
        finally:
            pass

    def test_frontend_standards_when_present(self) -> None:
        """Verify frontend workspace passes line, Stylus naming, and dep allowlist rules."""
        try:
            scanner = FrontendStandardsScanner()
            violations = scanner.m_scan_frontend("frontend")
            errors = [v.m_format() for v in violations if v.m_is_error()]
            assert errors == [], "\n".join(errors)
        except Exception:
            raise
        finally:
            pass
