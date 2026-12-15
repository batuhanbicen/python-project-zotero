from dataclasses import dataclass


@dataclass
class AppState:
    selected_reference_id: int | None = None
    selected_collection_id: int | None = None
    search_query: str = ""
    show_favorites: bool = False
