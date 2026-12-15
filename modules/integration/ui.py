"""Owned by the integration module. Replace the placeholder with real widgets."""
from app.placeholder import ModulePlaceholder


class IntegrationFrame(ModulePlaceholder):
    def __init__(self, parent, controller):
        super().__init__(parent, controller, 'DOI & export | Person 5', 'TODO: Crossref lookup, CSV and JSON export.')
