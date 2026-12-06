"""Frontend file-size, Stylus naming, and JS dependency allowlist scanner."""

import json
import re
from pathlib import Path

from tests.architecture.standards_validator.standards_config import (
    StandardsConfig,
    StandardsRuleId,
    ViolationSeverity,
)
from tests.architecture.standards_validator.standards_violation import StandardsViolation


class FrontendStandardsScanner:
    """Validates frontend/.vue, .ts, .js, .styl, and package.json rules."""

    __RE_ID_SELECTOR: re.Pattern[str] = re.compile(r"^\s*#[A-Za-z][A-Za-z0-9_-]*")
    __RE_CLASS_SELECTOR: re.Pattern[str] = re.compile(r"\.([A-Za-z][A-Za-z0-9_-]*)")

    def __init__(self, repo_root: Path | None = None) -> None:
        """Initialize frontend scanner."""
        try:
            self.__m_repo_root: Path = (
                repo_root.resolve()
                if repo_root is not None
                else StandardsConfig.s_GetRepoRoot()
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize FrontendStandardsScanner") from exc
        finally:
            pass

    def m_scan_frontend(self, frontend_rel: str = "frontend") -> list[StandardsViolation]:
        """Scan frontend workspace for line limits, Stylus rules, and allowed deps."""
        violations: list[StandardsViolation] = []
        try:
            root = self.__m_repo_root / frontend_rel
            if not root.is_dir():
                return violations
            for pkg_file in sorted(root.rglob("package.json")):
                if "node_modules" in pkg_file.parts:
                    continue
                self.__m_check_package_json(pkg_file, violations)
            for asset in sorted(root.rglob("*")):
                if not asset.is_file() or "node_modules" in asset.parts or "dist" in asset.parts:
                    continue
                if asset.suffix in (".ts", ".js", ".vue"):
                    self.__m_check_code_file(asset, violations)
                elif asset.suffix == ".styl":
                    self.__m_check_stylus_file(asset, violations)
            return violations
        except Exception as exc:
            raise RuntimeError(f"Frontend scan failed: {exc}") from exc
        finally:
            pass

    def __m_check_code_file(
        self, path: Path, violations: list[StandardsViolation]
    ) -> bool:
        """Check JS/TS/Vue line limit."""
        ok: bool = True
        try:
            rel = path.relative_to(self.__m_repo_root).as_posix()
            lines = len(path.read_text(encoding="utf-8").splitlines())
            if lines > StandardsConfig.HARD_FRONTEND_CODE_LINES:
                violations.append(
                    StandardsViolation(
                        StandardsRuleId.FRONTEND_LINE_LIMIT,
                        ViolationSeverity.ERROR,
                        rel,
                        lines,
                        f"Code file has {lines} lines "
                    f"(hard limit {StandardsConfig.HARD_FRONTEND_CODE_LINES})",
                    )
                )
                ok = False
            return ok
        except Exception:
            return False
        finally:
            pass

    def __m_check_stylus_file(
        self, path: Path, violations: list[StandardsViolation]
    ) -> bool:
        """Check Stylus line limit and .ra-* / no-#id selector rules."""
        ok: bool = True
        try:
            rel = path.relative_to(self.__m_repo_root).as_posix()
            raw_lines = path.read_text(encoding="utf-8").splitlines()
            if len(raw_lines) > StandardsConfig.HARD_STYLUS_LINES:
                violations.append(
                    StandardsViolation(
                        StandardsRuleId.FRONTEND_LINE_LIMIT,
                        ViolationSeverity.ERROR,
                        rel,
                        len(raw_lines),
                        f"Stylus file has {len(raw_lines)} lines "
                    f"(hard limit {StandardsConfig.HARD_STYLUS_LINES})",
                    )
                )
                ok = False
            for idx, line in enumerate(raw_lines, start=1):
                if self.__RE_ID_SELECTOR.match(line):
                    violations.append(
                        StandardsViolation(
                            StandardsRuleId.STYLUS_NAMING,
                            ViolationSeverity.ERROR,
                            rel,
                            idx,
                            "Do not style by #id selector; use .ra-* classes",
                        )
                    )
                    ok = False
                stripped = line.strip()
                if stripped.startswith(".") and not stripped.startswith(".."):
                    for m in self.__RE_CLASS_SELECTOR.finditer(stripped):
                        cls_name = m.group(1)
                        if not (
                            cls_name.startswith("ra-")
                            or cls_name.startswith("is-")
                            or cls_name.startswith("has-")
                        ):
                            violations.append(
                                StandardsViolation(
                                    StandardsRuleId.STYLUS_NAMING,
                                    ViolationSeverity.ERROR,
                                    rel,
                                    idx,
                                    f"Stylus class '.{cls_name}' must use .ra-*, .is-*, or .has-*",
                                )
                            )
                            ok = False
            return ok
        except Exception:
            return False
        finally:
            pass

    def __m_check_package_json(
        self, path: Path, violations: list[StandardsViolation]
    ) -> bool:
        """Verify runtime dependencies belong strictly to the approved allowlist."""
        ok: bool = True
        try:
            rel = path.relative_to(self.__m_repo_root).as_posix()
            data = json.loads(path.read_text(encoding="utf-8"))
            deps = data.get("dependencies", {})
            if isinstance(deps, dict):
                allowed = StandardsConfig.s_GetAllowedJsDeps()
                for dep_name in deps:
                    if dep_name not in allowed:
                        violations.append(
                            StandardsViolation(
                                StandardsRuleId.JS_DEPS,
                                ViolationSeverity.ERROR,
                                rel,
                                1,
                                f"Disallowed JS runtime dependency '{dep_name}'",
                            )
                        )
                        ok = False
            return ok
        except Exception:
            return False
        finally:
            pass
