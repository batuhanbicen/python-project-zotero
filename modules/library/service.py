"""Main service facade for the Library module."""
from __future__ import annotations

from core.contracts import ReferenceServiceInterface
from core.exceptions import ReferenceNotFoundError
from core.models import Collection, Reference
from modules.library.collections import CollectionService
from modules.library.search import SearchEngine
from modules.library.sorting import ReferenceSorter


class LibraryService:
    """Implements LibraryServiceInterface by coordinating search, sorting, collections, and favorites."""

    def __init__(
        self,
        reference_service: ReferenceServiceInterface,
        collection_service: CollectionService,
        search_engine: SearchEngine | None = None,
        sorter: ReferenceSorter | None = None,
    ) -> None:
        self.references = reference_service
        self.collections = collection_service
        self.search_engine = search_engine or SearchEngine()
        self.sorter = sorter or ReferenceSorter()

    def search(self, references: list[Reference], query: str) -> list[Reference]:
        return self.search_engine.search(references, query)

    def search_by_title(self, references: list[Reference], query: str) -> list[Reference]:
        return self.search_engine.search_by_title(references, query)

    def search_by_author(self, references: list[Reference], query: str) -> list[Reference]:
        return self.search_engine.search_by_author(references, query)

    def filter_by_year(self, references: list[Reference], year: int) -> list[Reference]:
        return self.search_engine.filter_by_year(references, year)

    def sort_references(
        self,
        references: list[Reference],
        field: str = "title",
        descending: bool = False,
    ) -> list[Reference]:
        return self.sorter.sort(references, field=field, descending=descending)

    def create_collection(self, name: str) -> int:
        return self.collections.create_collection(name)

    def get_collections(self) -> list[Collection]:
        return self.collections.get_collections()

    def rename_collection(self, collection_id: int, name: str) -> None:
        self.collections.rename_collection(collection_id, name)

    def delete_collection(self, collection_id: int) -> None:
        self.collections.delete_collection(collection_id)

    def add_to_collection(self, reference_id: int, collection_id: int) -> None:
        if self.references.get(reference_id) is None:
            raise ReferenceNotFoundError(f"Kaynak bulunamadı (ID: {reference_id}).")
        self.collections.add_to_collection(reference_id, collection_id)

    def remove_from_collection(self, reference_id: int, collection_id: int) -> None:
        self.collections.remove_from_collection(reference_id, collection_id)

    def get_collection_references(self, collection_id: int) -> list[Reference]:
        ref_ids = set(self.collections.get_reference_ids(collection_id))
        if not ref_ids:
            return []
        return [ref for ref in self.references.get_all() if ref.id in ref_ids]

    def get_favorite_references(self) -> list[Reference]:
        return self.search_engine.filter_favorites(self.references.get_all())

    def toggle_favorite(self, reference_id: int) -> bool:
        ref = self.references.get(reference_id)
        if ref is None:
            raise ReferenceNotFoundError(f"Kaynak bulunamadı (ID: {reference_id}).")
        ref.is_favorite = not ref.is_favorite
        self.references.update(ref)
        return ref.is_favorite