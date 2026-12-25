"""Reference list table with search and sorting controls."""
from __future__ import annotations

from collections.abc import Callable
from tkinter import ttk

import customtkinter as ctk

from core.models import Reference


class ReferenceListFrame(ctk.CTkFrame):
    """Displays searchable, sortable list of references using ttk.Treeview."""

    def __init__(
        self,
        parent,
        on_select: Callable[[int | None], None],
        on_query_change: Callable[[str, str], None],
        on_sort_change: Callable[[str, bool], None],
    ) -> None:
        super().__init__(parent)
        self.on_select = on_select
        self.on_query_change = on_query_change
        self.on_sort_change = on_sort_change
        self._suppress_select_event = False

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Üst kontrol çubuğu: Arama + Arama Alanı + Sıralama
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=0, column=0, padx=8, pady=8, sticky="ew")
        toolbar.grid_columnconfigure(0, weight=1)

        self.search_var = ctk.StringVar()
        self.search_entry = ctk.CTkEntry(
            toolbar,
            placeholder_text="Başlık veya yazar ara...",
            textvariable=self.search_var,
        )
        self.search_entry.grid(row=0, column=0, padx=(0, 6), sticky="ew")
        self.search_entry.bind("<KeyRelease>", self._emit_search)

        self.search_mode = ctk.CTkOptionMenu(
            toolbar,
            values=["Tümü", "Başlık", "Yazar"],
            width=90,
            command=lambda _: self._emit_search(),
        )
        self.search_mode.set("Tümü")
        self.search_mode.grid(row=0, column=1, padx=4)

        self.sort_menu = ctk.CTkOptionMenu(
            toolbar,
            values=["Başlık", "Yıl", "Yazar"],
            width=85,
            command=lambda _: self._emit_sort(),
        )
        self.sort_menu.set("Başlık")
        self.sort_menu.grid(row=0, column=2, padx=4)

        self.sort_desc_var = ctk.BooleanVar(value=False)
        self.sort_dir_btn = ctk.CTkButton(
            toolbar,
            text="A→Z",
            width=52,
            command=self._toggle_sort_direction,
        )
        self.sort_dir_btn.grid(row=0, column=3, padx=(4, 0))

        # Kaynak tablosu
        table_container = ctk.CTkFrame(self)
        table_container.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="nsew")
        table_container.grid_rowconfigure(0, weight=1)
        table_container.grid_columnconfigure(0, weight=1)

        columns = ("fav", "title", "authors", "year")
        self.tree = ttk.Treeview(
            table_container,
            columns=columns,
            show="headings",
            selectmode="browse",
        )
        self.tree.heading("fav", text="★")
        self.tree.heading("title", text="Başlık")
        self.tree.heading("authors", text="Yazarlar")
        self.tree.heading("year", text="Yıl")

        self.tree.column("fav", width=32, minwidth=28, anchor="center", stretch=False)
        self.tree.column("title", width=150, minwidth=100, anchor="w", stretch=True)
        self.tree.column("authors", width=110, minwidth=80, anchor="w", stretch=True)
        self.tree.column("year", width=50, minwidth=45, anchor="center", stretch=False)

        scrollbar = ttk.Scrollbar(table_container, orient="vertical", command=self.tree.yview)
        x_scrollbar = ttk.Scrollbar(table_container, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar.set, xscrollcommand=x_scrollbar.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        x_scrollbar.grid(row=1, column=0, sticky="ew")

        self.tree.bind("<<TreeviewSelect>>", self._handle_select)

        self.count_label = ctk.CTkLabel(self, text="Toplam kaynak: 0", anchor="w")
        self.count_label.grid(row=2, column=0, padx=10, pady=(0, 6), sticky="w")

    def _emit_search(self, _event=None) -> None:
        self.on_query_change(self.search_var.get(), self.search_mode.get())

    def _toggle_sort_direction(self) -> None:
        new_val = not self.sort_desc_var.get()
        self.sort_desc_var.set(new_val)
        self.sort_dir_btn.configure(text="Z→A" if new_val else "A→Z")
        self._emit_sort()

    def _emit_sort(self) -> None:
        mapping = {"Başlık": "title", "Yıl": "year", "Yazar": "author"}
        field = mapping.get(self.sort_menu.get(), "title")
        self.on_sort_change(field, self.sort_desc_var.get())

    def _handle_select(self, _event=None) -> None:
        if self._suppress_select_event:
            return
        selection = self.tree.selection()
        if not selection:
            self.on_select(None)
            return
        ref_id = int(selection[0])
        self.on_select(ref_id)

    def populate(self, references: list[Reference], selected_id: int | None = None) -> None:
        self._suppress_select_event = True
        try:
            for item in self.tree.get_children():
                self.tree.delete(item)

            for ref in references:
                if ref.id is None:
                    continue
                fav_mark = "★" if ref.is_favorite else ""
                authors_text = ", ".join(ref.authors) if ref.authors else "-"
                year_text = str(ref.year) if ref.year is not None else "-"
                self.tree.insert(
                    "",
                    "end",
                    iid=str(ref.id),
                    values=(fav_mark, ref.title, authors_text, year_text),
                )

            if selected_id is not None and self.tree.exists(str(selected_id)):
                self.tree.selection_set(str(selected_id))

            self.count_label.configure(text=f"Toplam kaynak: {len(references)}")
        finally:
            self._suppress_select_event = False