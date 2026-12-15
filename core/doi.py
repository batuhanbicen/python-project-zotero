"""Shared normalization only; Person 5 owns syntax and API validation."""


def normalize_doi(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    for prefix in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/", "doi:"):
        if value.lower().startswith(prefix):
            value = value[len(prefix):].strip()
            break
    return value.lower() or None
