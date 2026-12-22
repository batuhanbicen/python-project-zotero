"""Shared helpers for the project's plain-text citation styles."""
from core.contracts import CitationFormatter
from core.doi import normalize_doi
from core.exceptions import ValidationError
from core.models import Reference


def clean(value):
    return " ".join(str(value).split()) if value is not None else ""


def join(*parts, sep=", "):
    return sep.join(clean(p) for p in parts if clean(p))


def sentence(text):
    return text + "." if text and not text.endswith((".", "?", "!")) else text


def names(ref):
    """Yield (family, given) for 'Given Family' or 'Family, Given'."""
    for author in ref.authors or []:
        name = clean(author)
        if not name:
            continue
        if "," in name:
            family, given = name.split(",", 1)
        else:
            given, _, family = name.rpartition(" ")
        family, given = family.strip(), given.strip()
        if family or given:
            yield (family, given) if family else (given, "")


def initials(given):
    return " ".join(word[0].upper() + "." for word in given.split())


def page_label(pages):
    return "pp. " if any(c in pages for c in "-–—,") else "p. "


class PlainFormatter(CitationFormatter):
    def fields(self, ref: Reference):
        if ref.source_type not in ("book", "article"):
            raise ValidationError("Only books and journal articles are supported.")
        title = clean(ref.title)
        if not title:
            raise ValidationError("A reference title is required.")
        return title, clean(ref.year), clean(ref.volume), clean(ref.issue), clean(ref.pages)

    def finish(self, ref, *parts):
        doi = normalize_doi(ref.doi)
        link = "https://doi.org/" + doi if doi else clean(ref.url)
        return join(*parts, link, sep=" ")
