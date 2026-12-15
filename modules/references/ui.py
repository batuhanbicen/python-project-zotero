"""Owned by the references module. Replace the placeholder with real widgets."""
from app.placeholder import ModulePlaceholder


class ReferenceFrame(ModulePlaceholder):
    def __init__(self, parent, controller):
        super().__init__(parent, controller, 'Reference details | Person 1', 'TODO: add/edit/delete form, validation and SQLite repository.')
