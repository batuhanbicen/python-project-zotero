from core.models import Reference
from .base import PlainFormatter, clean, initials, join, names, sentence


def sentence_case(title):
    # Preserve uppercase abbreviations such as AI and PDF.
    # Lowercasing İ directly adds a combining dot to the resulting i.
    words = [word if word.isupper() else word.replace("İ", "i").lower()
             for word in title.split()]
    text = " ".join(words)
    return title[0].upper() + text[1:]


class APAFormatter(PlainFormatter):
    def format(self, reference: Reference) -> str:
        title, year, volume, issue, pages = self.fields(reference)
        authors = [join(family, initials(given)) for family, given in names(reference)]
        if len(authors) > 1:
            authors[-1] = "& " + authors[-1]
        title = sentence(sentence_case(title))
        first = sentence(join(*authors)) if authors else title
        date = f"({year or 'n.d.'})."
        if reference.source_type == "book":
            publication = clean(reference.publisher)
        else:
            number = volume + (f"({issue})" if issue else "")
            publication = join(reference.journal, number, pages)
        return self.finish(reference, first, date, title if authors else "", sentence(publication))
