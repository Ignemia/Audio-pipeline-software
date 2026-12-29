"""Where the product lines of processors and graphics cards become low or high."""

from src.hardware.chip_limit import ChipLimit
from src.hardware.enums import PartRating


class ChipLimitConstants:
    """The first line that fits a name counts, so laptop parts stand before desktop parts.

    Set by the maintainer: Ryzen 5 2600 and RTX 2060 are low; Ryzen 7 7800X3D, Ryzen 9 7900X,
    RTX 4070 Ti, RTX 4080 and RX 7900 XTX are high. The other lines are judged by about equal
    speed, graphics cards by AI inference and not by games. A limit is the number of a chip with
    its suffix: low up to it, high from it (ChipLimit).
    """

    TRADE_MARKS: str = r"\((?:R|TM)\)"  # taken out of a name before it is compared

    PROCESSORS: tuple[ChipLimit, ...] = (
        # AMD laptops
        ChipLimit(r"Ryzen AI Max\S* (?:PRO )?(?P<number>\d{3})", m_high_from="390"),
        ChipLimit(r"Ryzen AI \d"),
        ChipLimit(r"Ryzen 9 (?:PRO )?(?P<number>\d{4})HX", m_high_from="7940"),
        # new number, old cores
        ChipLimit(r"Ryzen [357] (?:PRO )?7[35]20[UC]", m_fixed=PartRating.LOW),
        ChipLimit(r"Ryzen [35] (?:PRO )?(?P<number>\d{4})[HUC]", "5500"),
        ChipLimit(r"Ryzen [79] (?:PRO )?(?P<number>\d{4})[HUC]", "4700"),
        # AMD desktops
        ChipLimit(r"Ryzen [357] (?:PRO )?8\d{3}[GF]"),  # half the cache of the 7000 series
        ChipLimit(r"Ryzen 3 (?:PRO )?(?P<number>\d{4,5})", "5299"),
        ChipLimit(r"Ryzen 5 (?:PRO )?(?P<number>\d{4,5})", "3400"),
        ChipLimit(r"Ryzen 7 (?:PRO )?(?P<number>\d{4,5})", "1800", "7800"),
        ChipLimit(r"Ryzen 9 (?:PRO )?(?P<number>\d{4,5})", m_high_from="7900"),
        ChipLimit(r"Threadripper (?:PRO )?(?P<number>\d{4})", m_high_from="3960"),
        ChipLimit(r"Athlon|\bFX-|\bA\d{1,2}-|\bE[12]-|Phenom|Sempron", m_fixed=PartRating.LOW),
        # Intel laptops
        ChipLimit(r"Ultra [79] (?P<number>\d{3})HX", m_high_from="255"),
        ChipLimit(r"Ultra X?\d (?:PRO )?\d{3}[HUV]"),
        ChipLimit(r"i[79]-(?P<number>\d{5})HX", m_high_from="13900"),
        ChipLimit(r"i3-(?P<number>1\d{3})(?:N?G\d|[UPHY])", "1215"),
        ChipLimit(r"i[579]-(?P<number>1\d{3})(?:N?G\d|[UPHY])", "1195"),
        ChipLimit(r"i\d-(?P<number>\d{5})[HUY]", "10750"),
        ChipLimit(r"i\d-(?P<number>\d{4})[HUYM]", "9750"),
        ChipLimit(r"Core \d (?:processor )?\d{3}[HU]"),
        # Intel desktops
        ChipLimit(r"Ultra \d (?P<number>\d{3})", m_high_from="245"),
        ChipLimit(r"i3-(?P<number>\d{4,5})", "10999"),
        ChipLimit(r"i5-14[45]\d{2}"),  # about as fast as the 13400, never high
        ChipLimit(r"i5-(?P<number>\d{4,5})", "10400", "13600"),
        ChipLimit(r"i7-(?P<number>\d{4,5})", "7700", "12700"),
        ChipLimit(r"i9-(?P<number>\d{4,5})", m_high_from="12900"),
        ChipLimit(
            r"i\d-\d{3}\b|i3-N\d|\bN\d{2,3}\b|Celeron|Pentium|Atom|Core ?2",
            m_fixed=PartRating.LOW,
        ),
    )
    GRAPHICS: tuple[ChipLimit, ...] = (
        # NVIDIA laptops; the last two digits of the number tell the class in a generation.
        # "00" is no class: professional cards such as "RTX 4000 Ada" are not of these lines.
        ChipLimit(r"RTX 20(?P<number>[1-9]0).*(?:Laptop|Max-Q)", "70"),
        ChipLimit(r"RTX 30(?P<number>[1-9]0).*(?:Laptop|Max-Q)", "60"),
        ChipLimit(r"RTX 40(?P<number>[1-9]0).*Laptop", "50", "90"),
        ChipLimit(r"RTX [5-9]0(?P<number>[1-9]0).*Laptop", m_high_from="80"),
        # NVIDIA desktops
        ChipLimit(r"RTX 20(?P<number>[1-9]0)(?P<suffix> SUPER| Ti)?", "60"),
        ChipLimit(r"RTX 30(?P<number>[1-9]0)(?P<suffix> Ti)?", "50 Ti", "90"),
        ChipLimit(
            r"RTX [4-9]0(?P<number>[1-9]0)(?P<suffix> Ti SUPER| Ti| SUPER)?", m_high_from="70 Ti"
        ),
        ChipLimit(r"RTX [56]000 Ada|RTX PRO [56]000", m_fixed=PartRating.HIGH),
        ChipLimit(r"\bGTX?\b|\bMX ?\d{3}|Quadro (?!RTX)", m_fixed=PartRating.LOW),
        # AMD
        ChipLimit(r"RX (?:Vega|\d{3}\b|5\d{3})", m_fixed=PartRating.LOW),
        ChipLimit(r"RX (?P<number>6\d{3})", "6650"),
        ChipLimit(r"RX (?P<number>7\d{3})(?P<suffix> XTX| XT)?", "7600", "7900 XTX"),
        ChipLimit(r"RX (?P<number>9\d{3})(?P<suffix> XT)?", m_high_from="9070 XT"),
        # Intel
        ChipLimit(r"Arc A3\d{2}", m_fixed=PartRating.LOW),
    )
