"""Shared data objects. Do not change fields without team agreement."""
from dataclasses import dataclass, field


@dataclass
class Reference:
    title: str
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    source_type: str = "article"
    doi: str | None = None
    journal: str = ""
    publisher: str = ""
    volume: str = ""
    issue: str = ""
    pages: str = ""
    url: str = ""
    abstract: str = ""
    is_favorite: bool = False
    id: int | None = None


@dataclass
class Collection:
    name: str
    id: int | None = None


@dataclass
class Attachment:
    reference_id: int
    original_name: str
    stored_path: str
    file_size: int
    id: int | None = None


@dataclass
class Note:
    reference_id: int
    content: str
    id: int | None = None
