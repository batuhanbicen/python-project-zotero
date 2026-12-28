"""Arayüz ve diğer modüllerin kullandığı kaynak işlemleri."""
from core.contracts import ReferenceRepositoryInterface
from core.exceptions import AttachmentError, ReferenceNotFoundError, ValidationError
from core.models import Reference
from modules.attachments.service import AttachmentService
from modules.references.validator import MAX_INTEGER, ReferenceValidator


class CleanupWarning(AttachmentError):
    """Silme tamamlandı, ancak yönetilen PDF kopyaları diskte kalmış olabilir."""


def _valid_id(value: object) -> bool:
    return type(value) is int and 0 < value <= MAX_INTEGER


class ReferenceService:
    def __init__(self, repository: ReferenceRepositoryInterface,
                 validator: ReferenceValidator | None = None,
                 attachments: AttachmentService | None = None):
        self.repository = repository
        self.validator = validator or ReferenceValidator()
        self.attachments = attachments

    def add(self, reference: Reference) -> int:
        clean = self.validator.validate(reference)
        if clean.id is not None:
            raise ValidationError("Yeni kaynağın kimliği boş olmalıdır.")
        return self.repository.add(clean)

    def get(self, reference_id: int) -> Reference | None:
        if not _valid_id(reference_id):
            return None
        return self.repository.get(reference_id)

    def get_all(self) -> list[Reference]:
        return self.repository.get_all()

    def update(self, reference: Reference) -> None:
        if not _valid_id(reference.id):
            raise ReferenceNotFoundError("Güncellenecek kaynak bulunamadı.")
        self.repository.update(self.validator.validate(reference))

    def delete(self, reference_id: int) -> None:
        if not _valid_id(reference_id):
            raise ReferenceNotFoundError("Silinecek kaynak bulunamadı.")
        if self.attachments is None:
            self.repository.delete(reference_id)
            return
        # Önce yolları al, sonra SQL işlemini tamamla. Rollback olursa dosyalara dokunulmaz.
        failed = self.attachments.delete_reference_with_files(reference_id, self.repository.delete)
        if failed:
            raise CleanupWarning(
                f"Kaynak silindi. {len(failed)} PDF kopyası silinemedi. Ayrıntılar uygulama günlüğünde."
            )
