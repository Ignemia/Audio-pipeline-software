"""Analysis geometry of the 16 formant bands, shared by the app and the training tools."""


class FormantBandConstants:
    """Changing any value here changes the network inputs and needs a retrained model."""

    SAMPLE_RATE: int = 16000
    HOP_SAMPLES: int = 320  # 20 ms
    FRAME_SAMPLES: int = 512  # 32 ms
    FFT_SIZE: int = 2048  # zero-padded: 7.8 Hz bins
    POINTS_PER_BAND: int = 10
    MEAN_POWER: float = 3.0  # cubed average, emphasises spectral peaks
    LOG_EPS: float = 1e-7
    SMOOTH_HOPS: int = 3
    FLOOR_SUB_WINDOW_HOPS: int = 75  # the floor remembers 1.5 to 3 s
    BAND_EDGES_HZ: tuple[tuple[float, float], ...] = (
        (100.0, 200.0),  # first formant
        (200.0, 300.0),
        (300.0, 400.0),
        (400.0, 500.0),
        (800.0, 1200.0),  # second formant
        (1200.0, 1600.0),
        (1600.0, 2000.0),
        (2000.0, 2500.0),
        (2500.0, 2750.0),  # third formant
        (2750.0, 3000.0),
        (3000.0, 3250.0),
        (3250.0, 3500.0),
        (3500.0, 4000.0),  # fourth and fifth formant
        (4000.0, 4500.0),
        (4500.0, 5000.0),
        (5000.0, 5500.0),
    )
