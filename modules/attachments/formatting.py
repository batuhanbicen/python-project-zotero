"""Small display helpers used by the attachment UI; kept GUI-free so they can be tested."""


def format_file_size(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    value = size / 1024
    for unit in ("KB", "MB"):
        if value < 1024:
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def note_preview(content: str, limit: int = 60) -> str:
    """First non-empty line of a note, shortened for a one-line list."""
    first_line = next((line.strip() for line in content.splitlines() if line.strip()), "")
    if len(first_line) <= limit:
        return first_line
    return first_line[: limit - 1].rstrip() + "…"
