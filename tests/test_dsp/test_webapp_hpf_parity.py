"""The high-pass dialog draws the response of the filter that runs."""

import json

import numpy as np

from src.dsp_core import NodeConfigMode
from src.dsp_nodes.highpass import HighPassFilterNode, HpfParamKeys, HpfSlopeOrder
from tests.support.webapp_module_runner import WebappModuleRunner

FREQUENCIES_HZ = (20.0, 50.0, 85.0, 120.0, 300.0, 1000.0)
CUTOFFS_HZ = (40.0, 85.0, 300.0)
Q_FACTORS = (0.5, 0.707, 2.0)
TOLERANCE_DB = 0.05  # the page draws the analog form
PAGE_SCRIPT = """
const { hpfGainDb } = await import('./src/workstation/hpfResponse.ts');
const cases = __CASES__;
process.stdout.write(JSON.stringify(cases.map(([cutoff, slope, q]) =>
  __FREQUENCIES__.map((frequency) => hpfGainDb(frequency, cutoff, slope, q)))));
"""


class TestWebappHpfParity:
    """A filter designed in another way would make the picture lie."""

    def test_the_curve_is_the_response_of_the_node(self) -> None:
        """Every slope, with low, neutral and strong resonance, at a few frequencies."""
        try:
            cases = [
                (cutoff, slope.value, q)
                for cutoff in CUTOFFS_HZ
                for slope in HpfSlopeOrder
                for q in Q_FACTORS
            ]
            script = PAGE_SCRIPT.replace("__CASES__", json.dumps(cases))
            curves = WebappModuleRunner.s_Evaluate(
                script.replace("__FREQUENCIES__", str(list(FREQUENCIES_HZ)))
            )
            node = HighPassFilterNode()
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            for (cutoff, slope, q), curve in zip(cases, curves, strict=True):
                assert node.m_set_parameter(HpfParamKeys.CUTOFF, cutoff).m_is_ok()
                assert node.m_set_parameter(HpfParamKeys.SLOPE, slope).m_is_ok()
                assert node.m_set_parameter(HpfParamKeys.Q_FACTOR, q).m_is_ok()
                response = node.m_get_magnitude_response_db(np.array(FREQUENCIES_HZ))
                assert np.allclose(curve, response, atol=TOLERANCE_DB), (cutoff, slope, q)
        except Exception:
            raise
        finally:
            pass
