def parse_durations(text):
    """Parse "1h30m" style durations, one per line, and return the total in seconds."""
    total_minutes = 0
    for line in text.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        minutes = 0
        hours_part = ""
        minutes_part = ""
        current = ""
        for ch in line:
            if ch.isdigit():
                current += ch
            elif ch == "h":
                hours_part = current
                current = ""
            elif ch == "m":
                minutes_part = current
                current = ""
            else:
                raise ValueError(f"cannot parse {line!r}")
        if current or (not hours_part and not minutes_part):
            raise ValueError(f"cannot parse {line!r}")
        minutes += int(hours_part or 0) * 60 + int(minutes_part or 0)
        total_minutes += minutes
    return total_minutes * 60
