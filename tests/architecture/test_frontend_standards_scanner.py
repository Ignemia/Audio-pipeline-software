"""The frontend scanner sees every selector, template class, style block and import."""

from pathlib import Path

from tests.architecture.standards_validator import FrontendStandardsScanner

STYLES = """.ra-card #ra-main
  color #fff
button.primary {
  color: #1a2b3c;
}
.ra-card
  &.active
    margin 0.5em
"""

COMPONENT = """<template>
  <div class="ra-box big" :class="kind"></div>
</template>
<script setup lang="ts">
import { ref } from 'vue';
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
