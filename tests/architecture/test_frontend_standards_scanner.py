"""The frontend scanner sees every selector, template class, style block and import."""

from pathlib import Path

import pytest

from tests.architecture.standards_validator import (
    FrontendStandardsScanner,
    StandardsConfig,
    StandardsRuleId,
)

STYLES = """.ra-card #ra-main
  color #fff
button.primary {
  color: #1a2b3c;
}
.ra-card
  &.active
    margin 0.5em
.ra-Card, .ra-card__a__b, .ra-card__name--long, .ra-card-name, .ra-cardinal
  color red
"""

COMPONENT = """<template>
  <div class="ra-box big" :class="kind"></div><i id="ra-lid" /><i id="lid" /><i :id="`lid-${n}`" />
</template>
<script setup lang="ts">
import { ref } from 'vue'; import Lid from './RaLid.vue';
import { sortBy } from 'lodash-es';
import { http } from '@shared/index';
import {
  Chart,
} from 'chart.js';
const load = () => import('moment');
</script>
<style lang="stylus">
.ra-box > .label
  color red
</style>
"""

PACKAGE = '{"dependencies": {"vue": "1"}, "devDependencies": {"vite": "1", "jquery": "1"}}'


class TestFrontendStandardsScanner:
    """Each gap of the frontend rules is reported, and allowed forms are not."""

    def test_reports_selectors_classes_and_libraries(self, tmp_path: Path) -> None:
        """One bad case of every kind is found at its line."""
        try:
            source = tmp_path / "frontend" / "app" / "src"
            source.mkdir(parents=True)
            (source / "page.styl").write_text(STYLES, encoding="utf-8")
            (source / "Box.vue").write_text(COMPONENT, encoding="utf-8")
            (source.parent / "package.json").write_text(PACKAGE, encoding="utf-8")
            scanner = FrontendStandardsScanner(tmp_path)
            found = {
                (Path(one.m_path).name, one.m_line, one.m_message.split("'")[1])
                for one in scanner.m_scan_frontend("frontend")
                if "'" in one.m_message
            }
            ids = [
                one.m_line
                for one in scanner.m_scan_frontend("frontend")
                if "#id" in one.m_message
            ]
            assert ids == [1]
            assert found == {
                ("page.styl", 3, ".primary"),
                ("page.styl", 7, ".active"),
                ("page.styl", 9, ".ra-Card"),
                ("page.styl", 9, ".ra-card__a__b"),
                ("page.styl", 9, ".ra-card-name"),
                ("Box.vue", 1, "Box"),
                ("Box.vue", 5, "Lid"),
                ("Box.vue", 2, "lid"),
                ("Box.vue", 2, "lid-${n}"),
                ("Box.vue", 2, ".big"),
                ("Box.vue", 14, ".label"),
                ("Box.vue", 10, "chart.js"),
                ("Box.vue", 11, "moment"),
                ("package.json", 1, "jquery"),
            }
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("name", "hard", "soft"),
        [
            (
                "long.ts",
                StandardsConfig.HARD_FRONTEND_CODE_LINES,
                StandardsConfig.SOFT_FRONTEND_CODE_LINES,
            ),
            (
                "RaLong.vue",
                StandardsConfig.HARD_FRONTEND_CODE_LINES,
                StandardsConfig.SOFT_FRONTEND_CODE_LINES,
            ),
            ("long.styl", StandardsConfig.HARD_STYLUS_LINES, StandardsConfig.SOFT_STYLUS_LINES),
        ],
    )
    def test_reports_long_files(self, tmp_path: Path, name: str, hard: int, soft: int) -> None:
        """One line over the soft target is a hint, one over the hard limit an error."""
        try:
            target = tmp_path / "frontend" / name
            target.parent.mkdir()
            results = []
            for count in (soft, soft + 1, hard, hard + 1):
                target.write_text("\n" * count, encoding="utf-8")
                found = FrontendStandardsScanner(tmp_path).m_scan_frontend("frontend")
                results.append([(one.m_rule, one.m_is_error()) for one in found])
            rule = StandardsRuleId.FRONTEND_LINE_LIMIT
            assert results == [[], [(rule, False)], [(rule, False)], [(rule, True)]]
        except Exception:
            raise
        finally:
            pass
