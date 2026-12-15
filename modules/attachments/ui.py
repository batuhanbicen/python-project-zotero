"""Owned by the attachments module. Replace the placeholder with real widgets."""
from app.placeholder import ModulePlaceholder


class AttachmentFrame(ModulePlaceholder):
    def __init__(self, parent, controller):
        super().__init__(parent, controller, 'Attachments & notes | Person 3', 'TODO: PDF attachment and note management.')
