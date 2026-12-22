"""Time handling scoped to TrainingRunQueue."""

from datetime import datetime, timedelta


def Queue_Deadline(until: str) -> float:
    """Return the moment meant by "10:45" or "-1:30", 0 for an empty text."""
    try:
        text = until.strip().replace("\u2212", "-").replace("\u2013", "-")
        if not text:
            return 0.0
        now = datetime.now()
        if text.startswith("-"):
            hours, minutes = text[1:].split(":")
            if not (hours.isdigit() and minutes.isdigit() and int(minutes) < 60):
                raise ValueError(text)
            left = timedelta(hours=int(hours), minutes=int(minutes))
            if not left:
                raise ValueError(text)
            return (now + left).timestamp()
        clock = datetime.strptime(text, "%H:%M")
        moment = now.replace(hour=clock.hour, minute=clock.minute, second=0, microsecond=0)
        return (moment if moment > now else moment + timedelta(days=1)).timestamp()
    except ValueError:
        raise
    finally:
        pass
