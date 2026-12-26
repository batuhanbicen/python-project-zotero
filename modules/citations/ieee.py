from core.models import Reference
from .base import PlainFormatter, initials, join, names, page_label, sentence


class IEEEFormatter(PlainFormatter):
    def format(self, reference: Reference) -> str:
        title, year, volume, issue, pages = self.fields(reference)
        authors = [join(initials(given), family, sep=" ") for family, given in names(reference)]
        byline = " and ".join(authors)
        if len(authors) > 2:
            byline = join(*authors[:-1], "and " + authors[-1])
        if reference.source_type == "book":
            return self.finish(reference, sentence(join(byline, title)),
                               sentence(join(reference.publisher, year)))
        publication = join(reference.journal, volume and "vol. " + volume,
                           issue and "no. " + issue, pages and page_label(pages) + pages, year)
        heading = sentence(title)
        if publication and heading.endswith("."):
            heading = heading.rstrip(".") + ","
        return self.finish(reference, join(byline, f'“{heading}”'), sentence(publication))
