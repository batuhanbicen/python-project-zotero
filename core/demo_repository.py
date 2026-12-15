"""In-memory fake for demos, never a production persistence mechanism."""
from copy import deepcopy

from core.contracts import ReferenceRepositoryInterface
from core.doi import normalize_doi
from core.exceptions import DuplicateReferenceError, ReferenceNotFoundError
from core.models import Reference


class FakeReferenceRepository(ReferenceRepositoryInterface):
    def __init__(self):
        self._references: dict[int, Reference] = {}
        self._next_id = 1

    def _check_doi(self, reference: Reference, excluded_id: int | None = None) -> None:
        doi = normalize_doi(reference.doi)
        if doi is not None and any(
            key != excluded_id and normalize_doi(item.doi) == doi
            for key, item in self._references.items()
        ):
            raise DuplicateReferenceError(f"DOI already exists: {doi}")

    def add(self, reference: Reference) -> int:
        self._check_doi(reference)
        item = deepcopy(reference)
        item.id = self._next_id
        item.doi = normalize_doi(item.doi)
        self._references[item.id] = item
        self._next_id += 1
        return item.id

    def get(self, reference_id: int) -> Reference | None:
        return deepcopy(self._references.get(reference_id))

    def get_all(self) -> list[Reference]:
        return deepcopy(list(self._references.values()))

    def update(self, reference: Reference) -> None:
        if reference.id not in self._references:
            raise ReferenceNotFoundError("Reference does not exist.")
        self._check_doi(reference, reference.id)
        item = deepcopy(reference)
        item.doi = normalize_doi(item.doi)
        self._references[item.id] = item

    def delete(self, reference_id: int) -> None:
        if reference_id not in self._references:
            raise ReferenceNotFoundError("Reference does not exist.")
        del self._references[reference_id]
