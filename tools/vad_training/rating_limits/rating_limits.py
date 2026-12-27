"""Between which numbers the values of a rating must lie."""

from tools.vad_training.goal_points import GoalPoints


class RatingLimits:
    """Used by TrainingRating: whatever is stored or typed is kept within them."""

    VALUES: dict[str, tuple[float, float]] = {
        "speech_power": (1.0, 10.0),
        "placement_share": (0.0, 1.0),
        "opening_penalty": (0.0, 1.0),
        "open_time_penalty": (0.0, 10.0),
        "whisper_power": (0.0, 10.0),
        "free_whisper": (0.0, 1.0),
        "survive_whisper": (0.1, 1.0),
        "singing_power": (0.0, 10.0),
        "free_singing": (0.0, 1.0),
        "survive_singing": (0.1, 1.0),
        "kinds_power": (0.0, 10.0),
        "resonance_bonus": (0.0, 0.2),
        "neurons_acceptable_min": (0.0, 200.0),
        "neurons_goldilocks_min": (0.0, 200.0),
        "neurons_goldilocks_max": (0.0, 200.0),
        "neurons_acceptable_max": (0.0, 200.0),
        "links_acceptable_min": (0.0, 8000.0),
        "links_goldilocks_min": (0.0, 8000.0),
        "links_goldilocks_max": (0.0, 8000.0),
        "links_acceptable_max": (0.0, 8000.0),
        "small_penalty": (0.0, 0.5),
        "steep_penalty": (0.1, 10.0),  # never 0: a larger excess must always cost more
        "links_small_penalty": (0.0, 0.5),
        "links_steep_penalty": (0.1, 10.0),
        "accept_error": (0.0, 0.5),
        "accept_kinds": (0.5, 1.0),
        "own_share": (0.0, 0.9),
        "others_share": (0.0, 0.9),
        **{f"goal_{name}": (0.0, 1.0) for name in GoalPoints.STANDARD},
        **{f"points_{name}": (0.0, GoalPoints.TOTAL) for name in GoalPoints.STANDARD},
        "gru_noise_most": (0.05, 1.0),
        "gru_noise_cost": (0.0, 1.0),
        "gru_noise_error": (0.0, 1.0),
    }
