"""The two ratings that the windows of this process show."""

from tools.vad_training.neuron_price import NeuronPrice
from tools.vad_training.point_scheme import PointScheme
from tools.vad_training.size_rule import SizeRule


class ShownSchemes:
    """Set by the settings page, read wherever points are shown. Trainings do not use it: their
    scheme is a part of the rule that is stored with them.
    """

    c_Stage: PointScheme = PointScheme()
    c_Whole: PointScheme = PointScheme()
    c_Size: SizeRule | None = None  # what the size costs a network for one voice; None: nothing
    c_Price: NeuronPrice | None = None  # the same for its neurons

    @staticmethod
    def s_Use(
        stage: PointScheme, whole: PointScheme, size: SizeRule | None = None,
        price: NeuronPrice | None = None,
    ) -> bool:
        """Show points by these from now on."""
        try:
            ShownSchemes.c_Stage, ShownSchemes.c_Whole = stage, whole
            ShownSchemes.c_Size, ShownSchemes.c_Price = size, price
            return True
        except Exception:
            raise
        finally:
            pass
