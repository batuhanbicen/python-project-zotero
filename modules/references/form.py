"""Aynı pencere hem yeni kayıt hem düzenleme için kullanılır."""
import logging
from collections.abc import Callable
from dataclasses import replace

import customtkinter as ctk

from app.theme import (ACCENT, BLUE, BODY_FONT, ERROR, FIELD, FONT, HOVER, INK, LINE, MUTED,
                       PADDING, PAPER, TITLE_FONT)
from core.exceptions import DatabaseError, ValidationError, ZoteroError
from core.models import Reference


class ReferenceForm(ctk.CTkToplevel):
    def __init__(self, parent, on_save: Callable[[Reference], int],
                 on_saved: Callable[[int], None], reference: Reference | None = None):
        super().__init__(parent, fg_color=PAPER)
        self.original = reference or Reference("")
        self.on_save = on_save
        self.on_saved = on_saved
        self.entries = {}
        self.labels = {}
        title = "Kaynağı düzenle" if reference else "Yeni kaynak"
        self.title(title)
        self.transient(parent.winfo_toplevel())
        self.geometry("660x630")
        self.minsize(500, 440)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=22, pady=(20, 10))
        ctk.CTkLabel(header, text=title, font=TITLE_FONT).pack(side="left")
        self.kind = ctk.CTkSegmentedButton(
            header, values=["Makale", "Kitap"], command=self._adapt_fields, selected_color=BLUE,
            selected_hover_color=HOVER, font=BODY_FONT, height=32,
            unselected_color="#475975", unselected_hover_color="#394c69", fg_color="#475975",
            text_color="white")
        self.kind.set("Kitap" if self.original.source_type == "book" else "Makale")
        self.kind.pack(side="right")

        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent", scrollbar_button_color=LINE)
        self.body.grid(row=1, column=0, sticky="nsew", padx=(16, 4))
        self.body.grid_columnconfigure(tuple(range(6)), weight=1, uniform="field")
        self._field("title", "Başlık *", 0, 0, 6)
        self._field("authors", "Yazarlar  (her satıra bir kişi)", 1, 0, 4, multiline=60)
        self._field("year", "Yayın yılı", 1, 4, 2)
        self._field("journal", "Dergi", 2, 0, 3)
        self._field("publisher", "Yayınevi", 2, 3, 3)
        self._field("volume", "Cilt", 3, 0, 2)
        self._field("issue", "Sayı", 3, 2, 2)
        self._field("pages", "Sayfalar", 3, 4, 2)
        self._field("doi", "DOI", 4, 0, 3)
        self._field("url", "URL", 4, 3, 3)
        self._field("abstract", "Özet", 5, 0, 6, multiline=82)

        self._adapt_fields(self.kind.get())

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=2, column=0, sticky="ew", padx=22, pady=(8, 16))
        footer.grid_columnconfigure(0, weight=1)
        self.error = ctk.CTkLabel(footer, text="", text_color=ERROR, font=BODY_FONT,
                                  justify="left", wraplength=230)
        self.error.grid(row=0, column=0, sticky="w")
        ctk.CTkButton(footer, text="Vazgeç", width=80, height=36, fg_color="transparent",
                      text_color=MUTED, hover_color=LINE, command=self.destroy).grid(row=0, column=1)
        self.save_button = ctk.CTkButton(footer, text="Kaydet", height=36, width=112,
                                         fg_color=BLUE, hover_color=HOVER, command=self.save)
        self.save_button.grid(row=0, column=2, padx=(PADDING, 0))
        self.bind("<Escape>", lambda _: self.destroy())
        self.bind("<Control-s>", lambda _: self.save())
        self.update_idletasks()
        root = parent.winfo_toplevel()
        x = root.winfo_rootx() + (root.winfo_width() - self.winfo_width()) // 2
        y = max(0, root.winfo_rooty() + (root.winfo_height() - self.winfo_height()) // 2)
        self.geometry(f"+{max(0, x)}+{y}")
        if not self.winfo_viewable():
            self.wait_visibility()
        self.grab_set()
        self.entries["title"].focus_set()

    def _field(self, name, label, row, col, span, multiline=0):
        placement = dict(column=col, columnspan=span, padx=6)
        self.labels[name] = ctk.CTkLabel(self.body, text=label, text_color=MUTED,
                                         font=(FONT, 12, "bold"), height=22)
        self.labels[name].grid(row=2*row, sticky="w", pady=(8, 3), **placement)
        options = dict(width=80, border_width=1, border_color=LINE, fg_color=FIELD, text_color=INK, font=BODY_FONT)
        value = getattr(self.original, name)
        if multiline:
            widget = ctk.CTkTextbox(self.body, height=multiline, wrap="word", **options)
            widget.insert("1.0", "\n".join(value) if name == "authors" else value)
        else:
            widget = ctk.CTkEntry(self.body, height=34, **options)
            widget.insert(0, "" if value is None else str(value))
        widget.grid(row=2*row+1, sticky="new", **placement)
        self.entries[name] = widget
        widget.bind("<FocusIn>", lambda _: widget.configure(border_color=ACCENT))
        widget.bind("<FocusOut>", lambda _: widget.configure(border_color=LINE))

    def _adapt_fields(self, kind):
        # Dolu alanları görünür tut. Tür değiştirildiğinde hiçbir bilgi kaybolmaz.
        book = kind == "Kitap"
        hide_journal = book and not self.entries["journal"].get()
        hide_issue = book and not self.entries["issue"].get()
        for key, hidden in (("journal", hide_journal), ("issue", hide_issue)):
            for widget in (self.labels[key], self.entries[key]):
                if hidden:
                    widget.grid_remove()
                else:
                    widget.grid()
        for key, col, span in (("publisher", 0 if hide_journal else 3, 6 if hide_journal else 3),
                               ("volume", 0, 3 if hide_issue else 2),
                               ("pages", 3 if hide_issue else 4, 3 if hide_issue else 2)):
            for widget in (self.labels[key], self.entries[key]):
                widget.grid_configure(column=col, columnspan=span)

    def read(self) -> Reference:
        values = {}
        for name, widget in self.entries.items():
            if isinstance(widget, ctk.CTkTextbox):
                values[name] = widget.get("1.0", "end-1c")
            else:
                values[name] = widget.get()
        year = values["year"].strip()
        if year and (not year.isdecimal() or len(year) > 19):
            raise ValidationError("Yayın yılı pozitif bir tam sayı olmalıdır.")
        values["year"] = int(year) if year else None
        values["authors"] = values["authors"].splitlines()
        values["source_type"] = "book" if self.kind.get() == "Kitap" else "article"
        return replace(self.original, **values)

    def save(self) -> None:
        try:
            key = self.on_save(self.read())
        except DatabaseError:
            logging.exception("Kaynak kaydedilemedi")
            self.error.configure(text="Veritabanına yazılamadı. Tekrar deneyin.")
            return
        except ZoteroError as exc:
            self.error.configure(text=str(exc))
            return
        self.destroy()
        self.on_saved(key)
