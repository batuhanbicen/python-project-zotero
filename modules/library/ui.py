"""Owned by the library module (Person 2). Main UI frame integrating sidebar and reference list."""
from __future__ import annotations

from tkinter import messagebox

import customtkinter as ctk

from core.config import DATABASE_PATH
from core.exceptions import ZoteroError
from core.models import Reference
from modules.library.collections import CollectionService
from modules.library.list_frame import ReferenceListFrame
from modules.library.repository import CollectionRepository
from modules.library.service import LibraryService
from modules.library.sidebar import SidebarFrame


class LibraryFrame(ctk.CTkFrame):
    """Main Library module frame compatible with AppController and demos."""

    def __init__(self, parent, controller, library_service: LibraryService | None = None) -> None:
        super().__init__(parent)
        self.controller = controller

        if library_service is None:
            repo = CollectionRepository(DATABASE_PATH)
            repo.init_schema()
            col_service = CollectionService(repo)
            self.library_service = LibraryService(controller.references, col_service)
        else:
            self.library_service = library_service

        self._filter_mode = "all"
        self._active_collection_id: int | None = None
        self._search_query = ""
        self._search_mode = "Tümü"
        self._sort_field = "title"
        self._sort_desc = False

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # Sol Menü (Sidebar)
        self.sidebar = SidebarFrame(
            self,
            library_service=self.library_service,
            on_filter_changed=self._on_filter_changed,
        )
        self.sidebar.grid(row=0, column=0, rowspan=2, padx=(6, 4), pady=6, sticky="nsew")

        # Orta Kaynak Listesi ve Arama/Sıralama
        self.list_frame = ReferenceListFrame(
            self,
            on_select=self._on_list_select,
            on_query_change=self._on_query_change,
            on_sort_change=self._on_sort_change,
        )
        self.list_frame.grid(row=0, column=1, padx=(4, 6), pady=(6, 4), sticky="nsew")

        # Alt Hızlı Aksiyon Çubuğu (Favori ve Koleksiyon İşlemleri)
        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.grid(row=1, column=1, padx=(4, 6), pady=(0, 6), sticky="ew")
        action_bar.grid_columnconfigure(0, weight=1)
        action_bar.grid_columnconfigure(1, weight=1)

        self.fav_btn = ctk.CTkButton(
            action_bar,
            text="★ Favori Yap / Kaldır",
            command=self._on_toggle_favorite,
        )
        self.fav_btn.grid(row=0, column=0, padx=(0, 4), pady=(0, 4), sticky="ew")

        self.add_col_btn = ctk.CTkButton(
            action_bar,
            text="Koleksiyona Ekle",
            command=self._on_add_to_collection,
        )
        self.add_col_btn.grid(row=0, column=1, padx=(4, 0), pady=(0, 4), sticky="ew")

        self.remove_col_btn = ctk.CTkButton(
            action_bar,
            text="Koleksiyondan Çıkar",
            command=self._on_remove_from_collection,
        )
        self.remove_col_btn.grid(row=1, column=0, columnspan=2, pady=(2, 0), sticky="ew")

        self._unsubscribe = self.controller.subscribe(self.refresh)
        self.bind("<Destroy>", self._on_destroy)
        self.refresh()

    def _on_destroy(self, event) -> None:
        if event.widget is self and self._unsubscribe:
            self._unsubscribe()
            self._unsubscribe = None

    def _on_filter_changed(self, mode: str, collection_id: int | None) -> None:
        self._filter_mode = mode
        self._active_collection_id = collection_id
        self.controller.state.selected_collection_id = collection_id
        self.controller.state.show_favorites = (mode == "favorites")
        self.refresh()

    def _on_query_change(self, query: str, mode: str) -> None:
        self._search_query = query
        self._search_mode = mode
        self.controller.state.search_query = query
        self.refresh()

    def _on_sort_change(self, field: str, descending: bool) -> None:
        self._sort_field = field
        self._sort_desc = descending
        self.refresh()

    def _on_list_select(self, reference_id: int | None) -> None:
        if reference_id != self.controller.state.selected_reference_id:
            self.controller.on_reference_selected(reference_id)

    def _get_visible_references(self) -> list[Reference]:
        if self._filter_mode == "favorites":
            refs = self.library_service.get_favorite_references()
        elif self._filter_mode == "collection" and self._active_collection_id is not None:
            refs = self.library_service.get_collection_references(self._active_collection_id)
        else:
            refs = self.controller.references.get_all()

        if self._search_query.strip():
            if self._search_mode == "Başlık":
                refs = self.library_service.search_by_title(refs, self._search_query)
            elif self._search_mode == "Yazar":
                refs = self.library_service.search_by_author(refs, self._search_query)
            else:
                refs = self.library_service.search(refs, self._search_query)

        return self.library_service.sort_references(
            refs, field=self._sort_field, descending=self._sort_desc
        )

    def refresh(self) -> None:
        try:
            visible = self._get_visible_references()
        except ZoteroError as exc:
            messagebox.showerror("Hata", str(exc))
            return
        self.list_frame.populate(visible, self.controller.state.selected_reference_id)

    def _on_toggle_favorite(self) -> None:
        ref_id = self.controller.state.selected_reference_id
        if ref_id is None:
            messagebox.showinfo("Bilgi", "Lütfen önce bir kaynak seçin.")
            return
        try:
            self.library_service.toggle_favorite(ref_id)
            self.controller.on_library_changed()
        except ZoteroError as exc:
            messagebox.showerror("Hata", str(exc))

    def _on_add_to_collection(self) -> None:
        ref_id = self.controller.state.selected_reference_id
        if ref_id is None:
            messagebox.showinfo("Bilgi", "Lütfen önce bir kaynak seçin.")
            return
        collections = self.library_service.get_collections()
        if not collections:
            messagebox.showinfo("Bilgi", "Önce sol menüden bir koleksiyon oluşturun.")
            return
        self._open_collection_picker(ref_id, collections)

    def _open_collection_picker(self, ref_id: int, collections) -> None:
        dialog = ctk.CTkToplevel(self)
        dialog.title("Koleksiyona Ekle")
        dialog.geometry("280x160")
        dialog.grab_set()

        names = [c.name for c in collections]
        name_to_id = {c.name: c.id for c in collections}

        ctk.CTkLabel(dialog, text="Koleksiyon seçin:").pack(padx=12, pady=(14, 6))
        menu = ctk.CTkOptionMenu(dialog, values=names)
        menu.set(names[0])
        menu.pack(padx=12, pady=6, fill="x")

        def confirm() -> None:
            cid = name_to_id[menu.get()]
            try:
                self.library_service.add_to_collection(ref_id, cid)
                dialog.destroy()
                self.controller.on_library_changed()
            except ZoteroError as exc:
                messagebox.showerror("Hata", str(exc))

        ctk.CTkButton(dialog, text="Ekle", command=confirm).pack(padx=12, pady=12)

    def _on_remove_from_collection(self) -> None:
        if self._filter_mode != "collection" or self._active_collection_id is None:
            messagebox.showinfo("Bilgi", "Önce sol menüden bir koleksiyon seçin.")
            return
        ref_id = self.controller.state.selected_reference_id
        if ref_id is None:
            messagebox.showinfo("Bilgi", "Lütfen çıkarılacak kaynağı seçin.")
            return
        try:
            self.library_service.remove_from_collection(ref_id, self._active_collection_id)
            self.controller.on_library_changed()
        except ZoteroError as exc:
            messagebox.showerror("Hata", str(exc))
