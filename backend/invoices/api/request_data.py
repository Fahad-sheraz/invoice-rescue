"""Reads values that the browser sent to us."""


def read_text(data, name):
    """Read one text value. Anything that is missing or not text counts as empty."""
    value = data.get(name, "") if hasattr(data, "get") else ""
    if not isinstance(value, str):
        return ""
    # PostgreSQL cannot store the invisible character NUL, so it must not get further than here.
    return value.replace("\x00", "")
