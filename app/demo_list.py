"""Temporary example list, not the finished library module."""
import customtkinter as ctk
from tkinter import ttk

from app.theme import PADDING


class DemoReferenceList(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        ctk.CTkLabel(self, text="Sample references (in memory)").pack(anchor="w", padx=PADDING, pady=PADDING)
        self.tree = ttk.Treeview(self, columns=("title", "author", "year"), show="headings", selectmode="browse")
        for field, width in (("title", 210), ("author", 125), ("year", 60)):
            self.tree.heading(field, text=field.title())
            self.tree.column(field, width=width, minwidth=40, stretch=field != "year")
        self.tree.pack(fill="both", expand=True, padx=PADDING, pady=(0, PADDING))
        self.tree.bind("<<TreeviewSelect>>", self._select)
        self._unsubscribe = controller.subscribe(self.refresh)
        self.refresh()

    def _select(self, _event):
        selected = self.tree.selection()
        reference_id = int(selected[0]) if selected else None
        if reference_id != self.controller.state.selected_reference_id:
            self.controller.on_reference_selected(reference_id)

    def refresh(self):
        # Do not rebuild the rows for selection-only changes.
        rows = {str(ref.id): (ref.title, ", ".join(ref.authors), ref.year or "")
                for ref in self.controller.references.get_all()}
        for iid in self.tree.get_children():
            if iid not in rows:
                self.tree.delete(iid)
        for iid, values in rows.items():
            if self.tree.exists(iid):
                self.tree.item(iid, values=values)
            else:
                self.tree.insert("", "end", iid=iid, values=values)
        wanted = self.controller.state.selected_reference_id
        if wanted is not None and self.tree.exists(str(wanted)):
            if self.tree.selection() != (str(wanted),):
                self.tree.selection_set(str(wanted))
        elif self.tree.selection():
            self.tree.selection_remove(*self.tree.selection())

    def destroy(self):
        self._unsubscribe()
        super().destroy()
