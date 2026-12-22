"""DOI sorgusunun adımlarını birleştirir. Veritabanına kayıt yapmaz."""
from core.doi import normalize_doi
from core.exceptions import ValidationError
from core.models import Reference
from modules.integration.crossref_client import CrossrefClient
from modules.integration.doi_validator import DOIValidator
from modules.integration.metadata_parser import MetadataParser


class IntegrationService:
    def __init__(self, client: CrossrefClient | None = None):
        self.client = client or CrossrefClient()
        self.validator = DOIValidator()
        self.parser = MetadataParser()

    def validate_doi(self, doi: str) -> bool:
        return self.validator.validate(doi)

    def fetch_metadata(self, doi: str) -> Reference:
        """DOI bilgisini getirir. Kaydetme kararı kullanıcıya aittir."""
        if not self.validate_doi(doi):
            raise ValidationError("Geçersiz DOI. Örnek: 10.1038/nature12373")

        data = self.client.get_work(normalize_doi(doi))
        return self.parser.parse(data)