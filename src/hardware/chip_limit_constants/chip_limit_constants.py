"""Where the product lines of processors and graphics cards become low or high."""

from src.hardware.chip_limit import ChipLimit


class ChipLimitConstants:
    """The first line that fits a name counts, so laptop parts stand before desktop parts.

    Set by the maintainer: Ryzen 5 2600 and RTX 2060 are low; Ryzen 7 7800X3D, Ryzen 9 7900X,
    RTX 4070 Ti, RTX 4080 and RX 7900 XTX are high. The other lines are judged by about equal
    speed, graphics cards by AI inference and not by games. The numbers are positions (ChipLimit).
    """

    ALL_LOW: int = 1_000_000
    TRADE_MARKS: str = r"\((?:R|TM)\)"  # taken out of a name before it is compared

    PROCESSORS: tuple[ChipLimit, ...] = (
        # AMD laptops
        ChipLimit(r"Ryzen AI Max\S* (?:PRO )?(?P<number>\d{3})", 0, 3900),
        ChipLimit(r"Ryzen AI \d"),
        ChipLimit(r"Ryzen 9 (?:PRO )?(?P<number>\d{4})HX", 0, 79400),
        ChipLimit(r"Ryzen [357] (?:PRO )?7[35]20[UC]", ALL_LOW),  # new number, old cores
        ChipLimit(r"Ryzen [35] (?:PRO )?(?P<number>\d{4})[HUC]", 55000),
        ChipLimit(r"Ryzen [79] (?:PRO )?(?P<number>\d{4})[HUC]", 47000),
        # AMD desktops
        ChipLimit(r"Ryzen [357] (?:PRO )?8\d{3}[GF]"),  # half the cache of the 7000 series
        ChipLimit(r"Ryzen 3 (?:PRO )?(?P<number>\d{4,5})", 52990),
        ChipLimit(r"Ryzen 5 (?:PRO )?(?P<number>\d{4,5})", 34000),
        ChipLimit(r"Ryzen 7 (?:PRO )?(?P<number>\d{4,5})", 18000, 78000),
        ChipLimit(r"Ryzen 9 (?:PRO )?(?P<number>\d{4,5})", 0, 79000),
        ChipLimit(r"Threadripper (?:PRO )?(?P<number>\d{4})", 0, 39600),
        ChipLimit(r"Athlon|\bFX-|\bA\d{1,2}-|\bE[12]-|Phenom|Sempron", ALL_LOW),
        # Intel laptops
        ChipLimit(r"Ultra [79] (?P<number>\d{3})HX", 0, 2550),
        ChipLimit(r"Ultra X?\d (?:PRO )?\d{3}[HUV]"),
        ChipLimit(r"i[79]-(?P<number>\d{5})HX", 0, 139000),
        ChipLimit(r"i3-(?P<number>1\d{3})(?:N?G\d|[UPHY])", 12150),
        ChipLimit(r"i[579]-(?P<number>1\d{3})(?:N?G\d|[UPHY])", 11950),
        ChipLimit(r"i\d-(?P<number>\d{5})[HUY]", 107500),
        ChipLimit(r"i\d-(?P<number>\d{4})[HUYM]", 97500),
        ChipLimit(r"Core \d (?:processor )?\d{3}[HU]"),
        # Intel desktops
        ChipLimit(r"Ultra \d (?P<number>\d{3})", 0, 2450),
        ChipLimit(r"i3-(?P<number>\d{4,5})", 109990),
        ChipLimit(r"i5-14[45]\d{2}"),  # about as fast as the 13400, never high
        ChipLimit(r"i5-(?P<number>\d{4,5})", 104000, 136000),
        ChipLimit(r"i7-(?P<number>\d{4,5})", 77000, 127000),
        ChipLimit(r"i9-(?P<number>\d{4,5})", 0, 129000),
        ChipLimit(r"i\d-\d{3}\b|i3-N\d|\bN\d{2,3}\b|Celeron|Pentium|Atom|Core ?2", ALL_LOW),
    )
    GRAPHICS: tuple[ChipLimit, ...] = (
        # NVIDIA laptops; the last two digits of the number tell the class in a generation
        ChipLimit(r"RTX 20(?P<number>\d0).*(?:Laptop|Max-Q)", 700),
        ChipLimit(r"RTX 30(?P<number>\d0).*(?:Laptop|Max-Q)", 609),
        ChipLimit(r"RTX 40(?P<number>\d0).*Laptop", 500, 900),
        ChipLimit(r"RTX [5-9]0(?P<number>\d0).*Laptop", 0, 800),
        # NVIDIA desktops
        ChipLimit(r"RTX 20(?P<number>\d0)(?P<suffix> SUPER| Ti)?", 600),
        ChipLimit(r"RTX 30(?P<number>[1-9]0)(?P<suffix> Ti)?", 509, 900),
        ChipLimit(r"RTX [4-9]0(?P<number>[1-9]0)(?P<suffix> Ti SUPER| Ti| SUPER)?", 0, 702),
        ChipLimit(r"RTX [56]000 Ada|RTX PRO [56]000", 0, 10),
        ChipLimit(r"\bGTX?\b|\bMX ?\d{3}|Quadro (?!RTX)", ALL_LOW),
        # AMD
        ChipLimit(r"RX (?:Vega|\d{3}\b|5\d{3})", ALL_LOW),
        ChipLimit(r"RX (?P<number>6\d{3})", 66509),
        ChipLimit(r"RX (?P<number>7\d{3})(?P<suffix> XTX| XT)?", 76000, 79002),
        ChipLimit(r"RX (?P<number>9\d{3})(?P<suffix> XT)?", 0, 90701),
        # Intel
        ChipLimit(r"Arc A3\d{2}", ALL_LOW),
    )
