"""Kaynak seçimi ve değişikliklerini ortak controller üzerinden yönetir."""
import logging
from dataclasses import replace
from tkinter import messagebox

import customtkinter as ctk

from app.controller import AppController
from app.theme import (ACCENT, BLUE, BODY_FONT, ERROR, FIELD, FONT, GOLD, HOVER, INK, LINE,
                       MUTED, PADDING, PAPER, TINT)
from core.exceptions import ZoteroError
from core.models import Reference
from modules.references.detail_frame import ReferenceDetailFrame
from modules.references.form import ReferenceForm
from modules.references.service import CleanupWarning


class ReferenceFrame(ctk.CTkFrame):
    def __init__(self, parent, controller: AppController, embedded=False):
        super().__init__(parent, fg_color=PAPER, corner_radius=10)
        self.controller = controller
        self.on_saved = None
        self.on_favorite = None
        if not embedded:
            self.add_button = ctk.CTkButton(self, text="+ Yeni kaynak", height=34,
                                            fg_color=BLUE, hover_color=HOVER, command=self.add)
            self.add_button.pack(fill="x", padx=PADDING, pady=(14, 0))
        self.actions = ctk.CTkFrame(self, fg_color="transparent")
        self.actions.pack(fill="x", padx=PADDING, pady=(12, 4))
        self.kind = ctk.CTkLabel(self.actions, text="", font=(FONT, 12, "bold"), height=26,
                                 fg_color=TINT, text_color=ACCENT, corner_radius=6)
        self.kind.pack(side="left")
        self.star = ctk.CTkButton(self.actions, text="", width=94, height=28,
                                 fg_color="transparent", hover_color=FIELD, command=self.favorite)
        self.star.pack(side="right")
        self.details = ReferenceDetailFrame(self)
        self.details.pack(fill="x", padx=PADDING, pady=(8, 14))

        self.buttons = buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(fill="x", padx=PADDING, pady=(4, 12))
        self.edit_button = ctk.CTkButton(buttons, text="Düzenle", width=100, height=34,
                                         font=BODY_FONT, command=self.edit, fg_color="transparent",
                                         text_color=INK, hover_color=LINE,
                                         border_width=1, border_color=LINE)
        self.edit_button.pack(side="left", expand=True, fill="x", padx=(0, 8))
        self.delete_button = ctk.CTkButton(buttons, text="Sil", width=74, height=34, font=BODY_FONT,
                                           command=self.delete, fg_color="transparent",
                                           text_color=ERROR, hover_color=("#ffe5e8", "#522934"))
        self.delete_button.pack(side="right")
        self.status = ctk.CTkLabel(self, text="", height=18, font=BODY_FONT, wraplength=240,
                                   text_color=("#187346", "#75da9e"))
        self._unsubscribe = controller.subscribe(self.refresh)
        self.refresh()

    def destroy(self):
        self._unsubscribe()
        super().destroy()

    def refresh(self):
        self.status.pack_forget()
        try:
            self.reference = self.controller.selected_reference()
        except ZoteroError:
            logging.exception("Kaynak okunamadı")
            self.reference = None
            self._message("Kaynak okunamadı.", ERROR)
        if self.reference:
            ref = self.reference
            if not self.actions.winfo_manager():
                self.actions.pack(before=self.details, fill="x", padx=PADDING, pady=(12, 4))
                self.buttons.pack(after=self.details, fill="x", padx=PADDING, pady=(4, 12))
            self.kind.configure(text="   Kitap   " if ref.source_type == "book" else "   Makale   ",
                                fg_color=("#eeeaff", "#372f5b") if ref.source_type == "book" else ("#ddf6ef", "#164441"),
                                text_color=("#6043ae", "#cbb5ff") if ref.source_type == "book" else ("#036257", "#77e1cd"))
            self.star.configure(text="★  Favoride" if ref.is_favorite else "☆  Favori",
                                text_color=GOLD if ref.is_favorite else MUTED)
        else:
            self.actions.pack_forget()
            self.buttons.pack_forget()
        self.details.show(self.reference)
        state = "normal" if self.reference else "disabled"
        self.edit_button.configure(state=state)
        self.delete_button.configure(state=state)

    def _message(self, text, color=("#187346", "#75da9e")):
        self.status.configure(text=text, text_color=color)
        self.status.pack(anchor="w", padx=PADDING, pady=(0, PADDING))

    def favorite(self):
        if not self.reference:
            return
        try:
            updated = replace(self.reference, is_favorite=not self.reference.is_favorite)
            self.controller.references.update(updated)
        except ZoteroError as exc:
            self._message(str(exc), ERROR)
            return
        self.controller.on_reference_changed()
        if self.on_favorite:
            self.on_favorite()

    def add(self):
        return ReferenceForm(self, self.controller.references.add, self._saved)

    def edit(self):
        if self.reference:
            return ReferenceForm(self, self._update, self._saved, self.reference)

    def _update(self, reference: Reference) -> int:
        self.controller.references.update(reference)
        return reference.id

    def _saved(self, key):
        self.controller.on_reference_changed()
        if self.controller.state.selected_reference_id != key:
            self.controller.on_reference_selected(key)
        if self.on_saved:
            self.on_saved()
        self._message("Kaynak kaydedildi.")

    def delete(self):
        ref = self.reference
        if not ref or not messagebox.askyesno(
            "Kaynağı sil", f"“{ref.title}” silinsin mi?\n\nBağlı notlar ve PDF kopyaları da "
            "silinecek. Orijinal PDF dosyaları korunacak.", parent=self, icon="warning", default="no"
        ):
            return
        warning = None
        try:
            self.controller.references.delete(ref.id)
        except CleanupWarning as exc:
            warning = str(exc)
        except ZoteroError as exc:
            logging.exception("Kaynak silinemedi")
            messagebox.showerror("Kaynak silinemedi", str(exc), parent=self)
            return
        self.controller.on_reference_changed()
        if warning:
            messagebox.showwarning("PDF temizliği", warning, parent=self)
        else:
            self._message("Kaynak silindi.")
