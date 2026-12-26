"""Kütüphane modülü bağlanana kadar kullanılan liste ve bağımsız demo görünümü."""
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

import customtkinter as ctk

from app.theme import (ACCENT, BODY_FONT, FIELD, FONT, INK, LINE, MUTED, PAPER,
                       TINT, TITLE_FONT, style_tables)


def normalize(text):
    return text.casefold().replace("i\u0307", "i").replace("ı", "i")


def item_icon(parent, book):
    """Tablo için iki küçük, saydam simge. Ek resim kütüphanesi gerekmez."""
    image = tk.PhotoImage(master=parent, width=26, height=20)
    if book:
        image.put("#9380ee", to=(4, 2, 18, 18))
        image.put("#d7ceff", to=(7, 2, 8, 17))
        image.put("#ffffff", to=(6, 15, 17, 17))
    else:
        image.put("#36abaf", to=(4, 1, 17, 18))
        image.put("#aff1e5", to=(12, 1, 17, 6))
        for y in (8, 11, 14):
            image.put("#ffffff", to=(6, y, 14, y+1))
    return image


class DemoReferenceList(ctk.CTkFrame):
    def __init__(self, parent, controller, title="Örnek kaynaklar", sidebar=False):
        super().__init__(parent, fg_color="transparent", corner_radius=0)
        self.controller = controller
        self.group = "all"
        self.query = ""
        self.sort_key = None
        self.reverse = False
        self.filters = {}
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        if sidebar:
            self._sidebar()

        self.card = card = ctk.CTkFrame(self, fg_color=PAPER, corner_radius=10)
        card.grid(row=0, column=1, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)
        bar = ctk.CTkFrame(card, fg_color="transparent")
        bar.grid(row=0, column=0, columnspan=2, sticky="ew", padx=18, pady=(15, 12))
        self.heading = ctk.CTkLabel(bar, text=title, font=TITLE_FONT, text_color=INK)
        self.heading.pack(side="left")
        self.count = ctk.CTkLabel(bar, text="", font=BODY_FONT, text_color=MUTED)
        self.count.pack(side="right")
        self._build_tree()
        self.empty = ctk.CTkLabel(card, text="", text_color=MUTED, font=(FONT, 14), justify="center")
        self.tree.bind("<<TreeviewSelect>>", self._select)
        self.tree.bind("<Configure>", lambda _: self.after_idle(self._resize))
        self.tree.bind("<ButtonRelease-1>", self._resize)
        self.visible = []
        self._widths = None
        self._unsubscribe = controller.subscribe(self.refresh)
        self.refresh()

    def _sidebar(self):
        side = ctk.CTkFrame(self, width=166, corner_radius=10, fg_color=PAPER)
        side.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        side.pack_propagate(False)
        for heading, entries in [
            ("KÜTÜPHANEM", [("all", "▤", "Tüm kaynaklar"), ("favorite", "★", "Favoriler")]),
            ("KAYNAK TÜRÜ", [("book", "▥", "Kitaplar"), ("article", "▧", "Makaleler")]),
        ]:
            ctk.CTkLabel(side, text=heading, font=(FONT, 11, "bold"), text_color=MUTED,
                         height=18).pack(anchor="w", padx=19, pady=(24, 10))
            for key, icon, label in entries:
                button = ctk.CTkButton(side, text=f"{icon}   {label}", anchor="w", height=38,
                                       border_spacing=9, hover_color=FIELD, font=(FONT, 13),
                                       command=lambda k=key: self.filter_by(k))
                button.pack(fill="x", padx=8, pady=2)
                self.filters[key] = (button, label)
        ctk.CTkLabel(side, text="●  Yerel kütüphane", text_color=("#177354", "#72d8b5"),
                     font=(FONT, 12)).pack(side="bottom", pady=12)

    def build_search(self, parent):
        box = ctk.CTkFrame(parent, fg_color=FIELD, border_width=1, border_color=LINE)
        self.search = ctk.CTkEntry(box, height=34, fg_color=FIELD, border_width=0, text_color=INK,
                                  placeholder_text="Başlık, yazar veya DOI ara", placeholder_text_color=MUTED)
        self.search.pack(side="left", expand=True, fill="x", padx=(8, 0), pady=2)
        self.clear = ctk.CTkButton(box, text="Ctrl+F", width=62, height=26, font=(FONT, 12),
                                  text_color=MUTED, fg_color="transparent", hover_color=LINE,
                                  command=self.clear_search)
        self.clear.pack(side="right", padx=5)
        self.search.bind("<KeyRelease>", self._search)
        self.search.bind("<Escape>", lambda _: self.clear_search())
        return box

    def focus_search(self):
        self.search.focus_set()
        self.search.select_range(0, "end")

    def clear_search(self):
        self.search.delete(0, "end")
        self._search()
        self.search.focus_set()

    def _search(self, _event=None):
        query = normalize(self.search.get().strip())
        if query == self.query:
            return
        self.query = query
        self.clear.configure(text="Temizle" if self.query else "Ctrl+F")
        self.filter_by(self.group)

    def filter_by(self, group):
        self.group = group
        self.refresh()
        selected = self.controller.state.selected_reference_id
        if selected is not None and not self.tree.exists(str(selected)):
            self.controller.on_reference_selected(None)

    def reveal_saved(self):
        """Yeni kayıt etkin filtrenin dışında kalmışsa onu görünür yap."""
        if not self.tree.exists(str(self.controller.state.selected_reference_id)):
            self.query = ""
            self.search.delete(0, "end")
            self.clear.configure(text="Ctrl+F")
            self.filter_by("all")

    def _build_tree(self):
        style_tables(self)
        self.icons = {key: item_icon(self, key == "book") for key in ("book", "article")}
        self.font = tkfont.Font(self, font=ttk.Style(self).lookup("Demo.Treeview", "font"))
        self.tree = ttk.Treeview(self.card, show="tree headings", columns=("author", "year"),
                                 style="Demo.Treeview", selectmode="browse", height=5)
        self.columns = {"#0": "Başlık", "author": "Yazar", "year": "Yıl"}
        for col, width in (("#0", 210), ("author", 115), ("year", 68)):
            self.tree.column(col, width=width, minwidth=55, stretch=col != "year")
            self.tree.heading(col, anchor="w", command=lambda k=col: self._sort(k))
        self.tree.grid(row=1, column=0, sticky="nsew", padx=(10, 0), pady=(0, 10))
        scroll = ctk.CTkScrollbar(self.card, command=self.tree.yview, button_color=LINE, width=10)
        scroll.grid(row=1, column=1, sticky="ns", pady=(0, 10))
        self.tree.configure(yscrollcommand=scroll.set)

    def _shorten(self, text, width):
        if self.font.measure(text) <= width:
            return text
        low, high = 0, len(text)
        while low < high:
            middle = (low + high + 1) // 2
            if self.font.measure(text[:middle] + "…") <= width:
                low = middle
            else:
                high = middle - 1
        return text[:low].rstrip() + "…"

    def _resize(self, _event=None):
        widths = self.tree.column("#0", "width"), self.tree.column("author", "width")
        if widths == self._widths:
            return
        self._widths = widths
        for ref in self.visible:
            title = ("★  " if ref.is_favorite else "") + ref.title
            authors = ", ".join(ref.authors) or "—"
            self.tree.item(str(ref.id), text=self._shorten(title, widths[0]-55),
                           values=(self._shorten(authors, widths[1]-12), ref.year or "—"))

    def _sort(self, col):
        self.reverse = self.sort_key == col and not self.reverse
        self.sort_key = col
        self.refresh()

    def _select(self, _event):
        selection = self.tree.selection()
        if selection and int(selection[0]) != self.controller.state.selected_reference_id:
            self.controller.on_reference_selected(int(selection[0]))

    def _visible(self, ref):
        if self.group == "favorite" and not ref.is_favorite:
            return False
        if self.group in ("article", "book") and self.group != ref.source_type:
            return False
        return not self.query or self.query in normalize(" ".join([ref.title, *ref.authors, ref.doi or ""]))

    def refresh(self):
        for key, (button, label) in self.filters.items():
            active = key == self.group
            button.configure(fg_color=TINT if active else "transparent",
                             text_color=ACCENT if active else INK)
            if active:
                self.heading.configure(text=label)
        refs = [r for r in self.controller.references.get_all() if self._visible(r)]
        if self.sort_key:
            key = {"#0": lambda r: normalize(r.title), "author": lambda r: normalize(" ".join(r.authors)),
                   "year": lambda r: r.year or 0}[self.sort_key]
            refs.sort(key=key, reverse=self.reverse)
            if self.sort_key == "year":
                refs.sort(key=lambda r: r.year is None)
        for col, label in self.columns.items():
            arrow = ("  ▼" if self.reverse else "  ▲") if col == self.sort_key else ""
            self.tree.heading(col, text=label + arrow)
        self.count.configure(text=f"{len(refs)} kaynak")
        if refs:
            self.empty.place_forget()
        else:
            text = ("Burada henüz kaynak yok.\nYeni kaynak ile ilk kaydını ekle."
                    if self.group == "all" and not self.query else "Eşleşen kaynak bulunamadı.")
            self.empty.configure(text=text)
            self.empty.place(relx=0.5, rely=0.5, anchor="center")
        ids = {str(r.id) for r in refs}
        if self.visible != refs:
            self.visible = refs
            for key in self.tree.get_children():
                if key not in ids:
                    self.tree.delete(key)
            for pos, ref in enumerate(refs):
                key = str(ref.id)
                if self.tree.exists(key):
                    self.tree.move(key, "", pos)
                    self.tree.item(key, image=self.icons[ref.source_type])
                else:
                    self.tree.insert("", pos, iid=key, image=self.icons[ref.source_type])
            self._widths = None
            self._resize()
        wanted = str(self.controller.state.selected_reference_id)
        if wanted in ids and self.tree.selection() != (wanted,):
            self.tree.selection_set(wanted)
            self.tree.focus(wanted)
            self.tree.see(wanted)
        elif wanted not in ids and self.tree.selection():
            self.tree.selection_remove(*self.tree.selection())

    def destroy(self):
        self._unsubscribe()
        super().destroy()
