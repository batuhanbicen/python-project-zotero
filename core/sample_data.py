import json

from core.config import SAMPLE_DIR
from core.demo_repository import FakeReferenceRepository
from core.models import Reference


def build_demo_repository() -> FakeReferenceRepository:
    repository = FakeReferenceRepository()
    with (SAMPLE_DIR / "references.json").open(encoding="utf-8") as file:
        for item in json.load(file):
            repository.add(Reference(**item))
    return repository
