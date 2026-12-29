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

    __RE_ID_SELECTOR: re.Pattern[str] = re.compile(r"#([A-Za-z_][A-Za-z0-9_-]*)")
    __RE_CLASS_SELECTOR: re.Pattern[str] = re.compile(r"\.([A-Za-z][A-Za-z0-9_-]*)")
    __RE_HEX_COLOR: re.Pattern[str] = re.compile(r"(?:[0-9a-fA-F]{3,4}){1,2}")
    __RE_BLOCK_COMMENT: re.Pattern[str] = re.compile(r"/\*.*?\*/", re.DOTALL)
    # Quoted text, interpolation and line comments hold no selectors.
    __RE_NOT_SELECTOR: re.Pattern[str] = re.compile(r"'[^']*'|\"[^\"]*\"|#\{[^}]*\}|//.*")
    __RE_STYLE_BLOCK: re.Pattern[str] = re.compile(r"<style\b[^>]*>(.*?)</style>", re.DOTALL)
    __RE_STATIC_CLASS: re.Pattern[str] = re.compile(r"(?<![:\w-])class=\"([^\"]*)\"")
    __RE_IMPORTS: tuple[re.Pattern[str], ...] = (
        re.compile(r"^\s*(?:import|export)\b[^'\";=()]*?\bfrom\s*['\"]([^'\"]+)['\"]", re.M),
        re.compile(r"^\s*import\s*['\"]([^'\"]+)['\"]", re.M),
        re.compile(r"\b(?:import|require)\s*\(\s*['\"]([^'\"]+)['\"]"),
    )
    __RE_VUE_IMPORT: re.Pattern[str] = re.compile(
        r"\bimport\s+(\w+)[^;'\"]*?from\s*['\"][^'\"]+\.vue['\"]"
    )
    __RE_COMPONENT: re.Pattern[str] = re.compile(r"Ra[A-Z]\w*")
    # An element id as an attribute, handed to a component, or named in script.
    __RE_ELEMENT_ID: re.Pattern[str] = re.compile(
        r"(?<![:\w-])(?:(?:title|window|text)-)?id=\"([^\"]*)\""
        r"|:id=\"`([^`]*)`"
        r"|\b(?:element|input|title|time|badge|row|text)Id: ['`]([^'`]*)['`]"
        r"|getElementById\(['\"]([^'\"]*)['\"]"
    )
    __VUE: StandardsRuleId = StandardsRuleId.VUE_NAMING
    __ID_PREFIX: str = "ra-"
    __CLASS_PREFIXES: tuple[str, ...] = ("ra-", "is-", "has-")
    # ra-block__element--modifier, each part in small letters joined by single hyphens
    __RE_BEM: re.Pattern[str] = re.compile(
        r"(ra-[a-z0-9]+(?:-[a-z0-9]+)*)((?:__[a-z0-9]+(?:-[a-z0-9]+)*)?(?:--[a-z0-9]+(?:-[a-z0-9]+)*)?)"
    )

    def __init__(self, repo_root: Path | None = None) -> None:
        """Initialize frontend scanner."""
        try:
            self.__m_repo_root: Path = (
                repo_root.resolve()
                if repo_root is not None
                else StandardsConfig.s_GetRepoRoot()
            )
            # Every ra- class met so far: its name, file and line
            self.__m_classes: list[tuple[str, str, int]] = []
        except Exception as exc:
            raise RuntimeError("Failed to initialize FrontendStandardsScanner") from exc
        finally:
            pass

    def m_scan_frontend(self, frontend_rel: str = "frontend") -> list[StandardsViolation]:
        """Scan frontend workspace for line limits, Stylus rules, and allowed deps."""
        violations: list[StandardsViolation] = []
        try:
            self.__m_classes = []
            root = self.__m_repo_root / frontend_rel
            if not root.is_dir():
                raise FileNotFoundError(f"{root} does not exist")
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
            self.__m_check_blocks(violations)
            return violations
        except Exception as exc:
            raise RuntimeError(f"Frontend scan failed: {exc}") from exc
        finally:
            pass

    def __m_check_code_file(
        self, path: Path, violations: list[StandardsViolation]
    ) -> bool:
        """Check JS/TS/Vue line limit, imports of app sources, and Vue classes and styles."""
        ok: bool = True
        try:
            rel = path.relative_to(self.__m_repo_root).as_posix()
            text = path.read_text(encoding="utf-8")
            if "src" in path.relative_to(self.__m_repo_root).parts:
                ok = self.__m_check_imports(rel, text, violations)
                ok = self.__m_check_component_names(path, rel, text, violations) and ok
                ok = self.__m_check_element_ids(rel, text, violations) and ok
            if path.suffix == ".vue":
                ok = self.__m_check_vue(rel, text, violations) and ok
            hard, soft = (
                StandardsConfig.HARD_FRONTEND_CODE_LINES,
                StandardsConfig.SOFT_FRONTEND_CODE_LINES,
            )
            return self.__m_check_length(rel, text, hard, soft, violations) and ok
        except Exception:
            raise
        finally:
            pass

    def __m_check_component_names(
        self, path: Path, rel: str, source: str, violations: list[StandardsViolation]
    ) -> bool:
        """A Vue component is Ra<Name>: its file, and the name it is imported with."""
        try:
            names = [(1, path.stem)] if path.suffix == ".vue" else []
            for found in self.__RE_VUE_IMPORT.finditer(source):
                names.append((source.count("\n", 0, found.start()) + 1, found[1]))
            bad = [(line, name) for line, name in names if not self.__RE_COMPONENT.fullmatch(name)]
            for line, name in bad:
                text = f"Component '{name}' must be named Ra<Name>"
                violations.append(self.__m_naming_error(rel, line, text, self.__VUE))
            return not bad
        except Exception:
            raise
        finally:
            pass

    def __m_check_element_ids(
        self, rel: str, source: str, violations: list[StandardsViolation]
    ) -> bool:
        """Every element id written in the source starts with ra-."""
        ok: bool = True
        try:
            for found in self.__RE_ELEMENT_ID.finditer(source):
                name = next(text for text in found.groups() if text is not None)
                if not name.startswith(self.__ID_PREFIX):
                    number = source.count("\n", 0, found.start()) + 1
                    text = f"Element id '{name}' must start with {self.__ID_PREFIX}"
                    violations.append(self.__m_naming_error(rel, number, text, self.__VUE))
                    ok = False
            return ok
        except Exception:
            raise
        finally:
            pass

    def __m_check_stylus_file(
        self, path: Path, violations: list[StandardsViolation]
    ) -> bool:
        """Check Stylus line limit and .ra-* / no-#id selector rules."""
        ok: bool = True
        try:
            rel = path.relative_to(self.__m_repo_root).as_posix()
            text = path.read_text(encoding="utf-8")
            hard, soft = StandardsConfig.HARD_STYLUS_LINES, StandardsConfig.SOFT_STYLUS_LINES
            ok = self.__m_check_length(rel, text, hard, soft, violations)
            return self.__m_check_selectors(rel, text, 1, violations) and ok
        except Exception:
            raise
        finally:
            pass

    def __m_check_length(
        self, rel: str, text: str, hard: int, soft: int, violations: list[StandardsViolation]
    ) -> bool:
        """Report a file over its hard limit as an error and one over the soft target as a hint."""
        try:
            count = len(text.splitlines())
            if count <= soft:
                return True
            is_error = count > hard
            limit = f"hard limit {hard}" if is_error else f"soft target {soft}"
            violations.append(
                StandardsViolation(
                    StandardsRuleId.FRONTEND_LINE_LIMIT,
                    ViolationSeverity.ERROR if is_error else ViolationSeverity.WARNING,
                    rel,
                    count,
                    f"File has {count} lines ({limit})",
                )
            )
            return not is_error
        except Exception:
            raise
        finally:
            pass

    def __m_check_selectors(
        self, rel: str, source: str, first_line: int, violations: list[StandardsViolation]
    ) -> bool:
        """Check every selector of Stylus source that starts at first_line of its file."""
        ok: bool = True
        try:
            code = self.__RE_BLOCK_COMMENT.sub(lambda found: "\n" * found[0].count("\n"), source)
            lines = [self.__RE_NOT_SELECTOR.sub("", line).rstrip() for line in code.splitlines()]
            filled = [index for index, line in enumerate(lines) if line.strip()]
            depths = {index: len(lines[index]) - len(lines[index].lstrip()) for index in filled}
            for position, index in enumerate(filled):
                line = lines[index]
                following = filled[position + 1] if position + 1 < len(filled) else index
                # A rule line opens a block (brace or deeper indent) or continues a selector list.
                if "{" in line:
                    line = line.split("{", 1)[0]
                elif not line.endswith(",") and depths[following] <= depths[index]:
                    continue
                number = first_line + index
                for found in self.__RE_ID_SELECTOR.finditer(line):
                    if not self.__RE_HEX_COLOR.fullmatch(found[1]):
                        text = "Do not style by #id selector; use .ra-* classes"
                        violations.append(self.__m_naming_error(rel, number, text))
                        ok = False
                names = [found[1] for found in self.__RE_CLASS_SELECTOR.finditer(line)]
                ok = self.__m_check_class_names(rel, number, names, violations) and ok
            return ok
        except Exception:
            raise
        finally:
            pass

    def __m_check_class_names(
        self, rel: str, number: int, names: list[str], violations: list[StandardsViolation]
    ) -> bool:
        """Report every class name without a known prefix, and every ra- name that is not BEM."""
        ok: bool = True
        try:
            for name in names:
                if not name.startswith(self.__CLASS_PREFIXES):
                    text = f"Class '.{name}' must use .ra-*, .is-*, or .has-*"
                elif name.startswith(self.__ID_PREFIX) and not self.__RE_BEM.fullmatch(name):
                    text = f"Class '.{name}' must read .ra-block__element--modifier"
                else:
                    self.__m_classes.append((name, rel, number))
                    continue
                violations.append(self.__m_naming_error(rel, number, text))
                ok = False
            return ok
        except Exception:
            raise
        finally:
            pass

    def __m_check_blocks(self, violations: list[StandardsViolation]) -> bool:
        """Report ra-card-title beside a block ra-card: a part is written ra-card__title."""
        ok: bool = True
        try:
            parts = [
                (found[1], found[2], rel, number)
                for name, rel, number in self.__m_classes
                if (found := self.__RE_BEM.fullmatch(name))
            ]
            # The apps share no page, so a block of one says nothing about the names of another.
            blocks = {(rel.split("/")[1], block) for block, rest, rel, _ in parts if not rest}
            for name, rest, rel, number in parts:
                words = name.split("-")
                owners = ("-".join(words[:end]) for end in range(2, len(words)))
                owner = next((one for one in owners if (rel.split("/")[1], one) in blocks), None)
                if owner is None or name in StandardsConfig.SEPARATE_CSS_BLOCKS:
                    continue
                text = f"Class '.{name}{rest}' hides a part of .{owner}: write .{owner}__*"
                violations.append(self.__m_naming_error(rel, number, text))
                ok = False
            return ok
        except Exception:
            raise
        finally:
            pass

    def __m_naming_error(
        self,
        rel: str,
        number: int,
        text: str,
        rule: StandardsRuleId = StandardsRuleId.STYLUS_NAMING,
    ) -> StandardsViolation:
        """Build one naming error."""
        try:
            return StandardsViolation(rule, ViolationSeverity.ERROR, rel, number, text)
        except Exception:
            raise
        finally:
            pass

    def __m_check_vue(
        self, rel: str, source: str, violations: list[StandardsViolation]
    ) -> bool:
        """Check the static classes of the template and the selectors of every style block."""
        ok: bool = True
        try:
            for found in self.__RE_STATIC_CLASS.finditer(source):
                number = source.count("\n", 0, found.start()) + 1
                ok = self.__m_check_class_names(rel, number, found[1].split(), violations) and ok
            for found in self.__RE_STYLE_BLOCK.finditer(source):
                number = source.count("\n", 0, found.start(1)) + 1
                ok = self.__m_check_selectors(rel, found[1], number, violations) and ok
            return ok
        except Exception:
            raise
        finally:
            pass

    def __m_check_imports(
        self, rel: str, source: str, violations: list[StandardsViolation]
    ) -> bool:
        """Every library an app source imports must be an allowed runtime dependency."""
        ok: bool = True
        try:
            allowed = StandardsConfig.s_GetAllowedJsDeps()
            for pattern in self.__RE_IMPORTS:
                for found in pattern.finditer(source):
                    target = found[1]
                    if target.startswith((".", "/", *StandardsConfig.LOCAL_JS_IMPORTS)):
                        continue
                    parts = target.split("/")
                    name = "/".join(parts[: 2 if target.startswith("@") else 1])
                    if name not in allowed:
                        number = source.count("\n", 0, found.start(1)) + 1
                        violations.append(
                            StandardsViolation(
                                StandardsRuleId.JS_DEPS,
                                ViolationSeverity.ERROR,
                                rel,
                                number,
                                f"Disallowed JS import '{target}'",
                            )
                        )
                        ok = False
            return ok
        except Exception:
            raise
        finally:
            pass

    def __m_check_package_json(
        self, path: Path, violations: list[StandardsViolation]
    ) -> bool:
        """Verify runtime and development dependencies against their approved lists."""
        ok: bool = True
        try:
            rel = path.relative_to(self.__m_repo_root).as_posix()
            data = json.loads(path.read_text(encoding="utf-8"))
            runtime = StandardsConfig.s_GetAllowedJsDeps()
            for section, allowed in (
                ("dependencies", runtime),
                ("devDependencies", runtime | StandardsConfig.ALLOWED_JS_DEV_DEPS),
            ):
                for dep_name in data.get(section, {}):
                    if dep_name not in allowed and dep_name not in StandardsConfig.LOCAL_JS_IMPORTS:
                        violations.append(
                            StandardsViolation(
                                StandardsRuleId.JS_DEPS,
                                ViolationSeverity.ERROR,
                                rel,
                                1,
                                f"Disallowed JS dependency '{dep_name}' in {section}",
                            )
                        )
                        ok = False
            return ok
        except Exception:
            raise
        finally:
            pass
