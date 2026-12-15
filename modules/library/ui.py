"""Owned by the library module. Replace the placeholder with real widgets."""
from app.placeholder import ModulePlaceholder


class LibraryFrame(ModulePlaceholder):
    def __init__(self, parent, controller):
        super().__init__(parent, controller, 'Library | Person 2', 'TODO: collections, favorites, search and sorting.')
