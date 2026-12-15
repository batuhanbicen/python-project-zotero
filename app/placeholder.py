"""Temporary visual placeholder. Replace with your own module's CTkFrame."""
import customtkinter as ctk

from app.controller import AppController
from app.theme import PADDING, TITLE_FONT


class ModulePlaceholder(ctk.CTkFrame):
    def __init__(self, parent, controller: AppController, title: str, detail: str):
        super().__init__(parent)
        self.controller = controller
        ctk.CTkLabel(self, text=title, font=TITLE_FONT).pack(anchor="w", padx=PADDING, pady=(PADDING, 4))
        ctk.CTkLabel(self, text=detail, wraplength=320, justify="left").pack(anchor="w", padx=PADDING, pady=4)
        self.selected_label = ctk.CTkLabel(self, text="", wraplength=320, justify="left")
        self.selected_label.pack(anchor="w", padx=PADDING, pady=(4, PADDING))
        self._unsubscribe = controller.subscribe(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        reference = self.controller.selected_reference()
        text = f"Selected: {reference.title} (#{reference.id})" if reference else "No reference selected"
        self.selected_label.configure(text=text)

    def destroy(self):
        self._unsubscribe()
        super().destroy()
