from core.models import Reference
from .base import PlainFormatter, join, names, page_label, sentence


class MLAFormatter(PlainFormatter):
    def format(self, reference: Reference) -> str:
        title, year, volume, issue, pages = self.fields(reference)
        authors = list(names(reference))
        byline = join(*authors[0]) if authors else ""
        if len(authors) == 2:
            family, given = authors[1]
            byline += ", and " + join(given, family, sep=" ")
        elif len(authors) > 2:
            byline += ", et al."
        if reference.source_type == "book":
            heading = sentence(title)
            publication = join(reference.publisher, year)
        else:
            heading = f'“{sentence(title)}”'
            publication = join(reference.journal, volume and "vol. " + volume,
                               issue and "no. " + issue, year, pages and page_label(pages) + pages)
        return self.finish(reference, sentence(byline), heading, sentence(publication))
