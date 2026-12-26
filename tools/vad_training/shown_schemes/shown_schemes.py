"""The two ratings that the windows of this process show."""

from tools.vad_training.point_scheme import PointScheme


class ShownSchemes:
    """Set by the settings page, read wherever points are shown. Trainings do not use it: their
    scheme is a part of the rule that is stored with them.
    """

    c_Stage: PointScheme = PointScheme()
    c_Whole: PointScheme = PointScheme()

    @staticmethod
    def s_Use(stage: PointScheme, whole: PointScheme) -> bool:
        """Show points by these from now on."""
        try:
            ShownSchemes.c_Stage, ShownSchemes.c_Whole = stage, whole
            return True
        except Exception:
            raise
        finally:
            pass
