"""Business logic for managing library collections."""
from __future__ import annotations

from core.exceptions import ValidationError
from core.models import Collection
from modules.library.repository import CollectionRepository


class CollectionService:
    """Validates and coordinates collection operations."""

    def __init__(self, repository: CollectionRepository) -> None:
        self.repository = repository

    @staticmethod
    def _validate_name(name: str) -> str:
        if not isinstance(name, str):
            raise ValidationError("Koleksiyon adı metin olmalıdır.")
        clean_name = name.strip()
        if not clean_name:
            raise ValidationError("Koleksiyon adı boş olamaz.")
        return clean_name

    def create_collection(self, name: str) -> int:
        return self.repository.create(self._validate_name(name))

    def get_collections(self) -> list[Collection]:
        return self.repository.get_all()

    def rename_collection(self, collection_id: int, name: str) -> None:
        self.repository.rename(collection_id, self._validate_name(name))

    def delete_collection(self, collection_id: int) -> None:
        self.repository.delete(collection_id)

    def add_to_collection(self, reference_id: int, collection_id: int) -> None:
        self.repository.add_reference(reference_id, collection_id)

    def remove_from_collection(self, reference_id: int, collection_id: int) -> None:
        self.repository.remove_reference(reference_id, collection_id)

    def get_reference_ids(self, collection_id: int) -> list[int]:
        return self.repository.get_reference_ids(collection_id)

    def get_collection_ids_for_reference(self, reference_id: int) -> list[int]:
        return self.repository.get_collection_ids_for_reference(reference_id)