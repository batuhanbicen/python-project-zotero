"""DOI sorgusu ve dışa aktarma işlemlerini birleştirir. Veritabanına kayıt yapmaz."""
import logging
from pathlib import Path

from core.doi import normalize_doi
from core.exceptions import ValidationError, ZoteroError
from core.models import Reference
from modules.integration.crossref_client import CrossrefClient
from modules.integration.doi_validator import DOIValidator
from modules.integration.exporter import CSVExporter, JSONExporter
from modules.integration.metadata_parser import MetadataParser

logger = logging.getLogger(__name__)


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

    def export_csv(self, references: list[Reference], path: Path) -> None:
        self._export(CSVExporter(), references, path)

    def export_json(self, references: list[Reference], path: Path) -> None:
        self._export(JSONExporter(), references, path)

    def _export(self, exporter, references: list[Reference], path: Path) -> None:
        try:
            exporter.export(references, path)
        except OSError as error:
            logger.error("Dışa aktarma hatası: %s", type(error).__name__)
            raise ZoteroError(
                "Dosya kaydedilemedi. Dosya başka bir programda açık olabilir."
            ) from error