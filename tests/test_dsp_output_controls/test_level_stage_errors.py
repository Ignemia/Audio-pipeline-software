"""An error inside a level stage reaches its node with the cause."""

import numpy as np
import pytest

from src.dsp_output_controls import ILevelStage, SafetyLimiter
from tests.test_dsp_output_controls.utils import Stage_Make_Cap, Stage_Make_Gain

BLOCK = 64


class TestLevelStageErrors:
    """A block that cannot be written stands for any failing step."""

    @pytest.mark.parametrize("stage", [Stage_Make_Cap(), Stage_Make_Gain(), SafetyLimiter()])
    def test_the_cause_is_kept(self, stage: ILevelStage) -> None:
        """The stage raises instead of answering False, which would hide what went wrong."""
        try:
            block = np.full(BLOCK, 0.5, dtype=np.float32)
            block.flags.writeable = False
            with pytest.raises(RuntimeError) as raised:
                stage.m_process_inplace(block, BLOCK)
            cause: BaseException | None = raised.value
            while cause is not None and cause.__cause__ is not None:
                cause = cause.__cause__
            assert isinstance(cause, ValueError)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("stage", [Stage_Make_Cap(), Stage_Make_Gain(), SafetyLimiter()])
    def test_refused_arguments_answer_false(self, stage: ILevelStage) -> None:
        """A negative sample count is refused, not an error."""
        try:
            assert stage.m_process_inplace(np.zeros(BLOCK, dtype=np.float32), -1) is False
        except Exception:
            raise
        finally:
            pass
