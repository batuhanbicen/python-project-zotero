"""Sidebar widget for collections and favorite filtering."""
from __future__ import annotations

from collections.abc import Callable
from tkinter import simpledialog, messagebox

import customtkinter as ctk

from core.exceptions import ZoteroError
from core.models import Collection
from modules.library.service import LibraryService


class SidebarFrame(ctk.CTkFrame):
    """Displays navigation filters (All, Favorites) and collection controls."""

    def __init__(
        self,
        parent,
        library_service: LibraryService,
        on_filter_changed: Callable[[str, int | None], None],
    ) -> None:
        super().__init__(parent, width=210)
        self.library_service = library_service
        self.on_filter_changed = on_filter_changed
        self.active_mode = "all"  # "all" | "favorites" | "collection"
        self.active_collection_id: int | None = None
        self._collections: list[Collection] = []

        self.grid_rowconfigure(4, weight=1)
        self.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            self,
            text="KÜTÜPHANE",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        title.grid(row=0, column=0, padx=10, pady=(10, 6), sticky="w")

        self.btn_all = ctk.CTkButton(
            self,
            text="Tüm Kaynaklar",
            anchor="w",
            command=lambda: self._select_filter("all", None),
        )
        self.btn_all.grid(row=1, column=0, padx=8, pady=3, sticky="ew")

        self.btn_favorites = ctk.CTkButton(
            self,
            text="★ Favoriler",
            anchor="w",
            fg_color="transparent",
            text_color=("gray10", "gray90"),
            command=lambda: self._select_filter("favorites", None),
        )
        self.btn_favorites.grid(row=2, column=0, padx=8, pady=3, sticky="ew")

        col_header = ctk.CTkLabel(
            self,
            text="KOLEKSİYONLAR",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        col_header.grid(row=3, column=0, padx=10, pady=(14, 4), sticky="w")

        self.collection_scroll = ctk.CTkScrollableFrame(self)
        self.collection_scroll.grid(row=4, column=0, padx=6, pady=4, sticky="nsew")
        self.collection_scroll.grid_columnconfigure(0, weight=1)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=5, column=0, padx=6, pady=(4, 8), sticky="ew")
        btn_frame.grid_columnconfigure((0, 1, 2), weight=1)

        ctk.CTkButton(
            btn_frame,
            text="+ Ekle",
            width=55,
            command=self._on_add_collection,
        ).grid(row=0, column=0, padx=2, sticky="ew")

        ctk.CTkButton(
            btn_frame,
            text="Adlandır",
            width=60,
            command=self._on_rename_collection,
        ).grid(row=0, column=1, padx=2, sticky="ew")

        ctk.CTkButton(
            btn_frame,
            text="Sil",
            width=45,
            fg_color="#b91c1c",
            hover_color="#991b1b",
            command=self._on_delete_collection,
        ).grid(row=0, column=2, padx=2, sticky="ew")

        self.refresh()

    def _select_filter(self, mode: str, collection_id: int | None) -> None:
        self.active_mode = mode
        self.active_collection_id = collection_id
        self._update_button_styles()
        self.on_filter_changed(mode, collection_id)

    def _update_button_styles(self) -> None:
        default_fg = ("#2563eb", "gray25")
        self.btn_all.configure(
            fg_color=default_fg if self.active_mode == "all" else "transparent"
        )
        self.btn_favorites.configure(
            fg_color=default_fg if self.active_mode == "favorites" else "transparent"
        )
        for child in self.collection_scroll.winfo_children():
            if hasattr(child, "_collection_id"):
                is_active = (
                    self.active_mode == "collection"
                    and child._collection_id == self.active_collection_id
                )
                child.configure(fg_color=default_fg if is_active else "transparent")

    def refresh(self) -> None:
        for child in self.collection_scroll.winfo_children():
            child.destroy()

        try:
            self._collections = self.library_service.get_collections()
        except ZoteroError as exc:
            messagebox.showerror("Hata", str(exc))
            return

        for idx, col in enumerate(self._collections):
            btn = ctk.CTkButton(
                self.collection_scroll,
                text=col.name,
                anchor="w",
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                command=lambda cid=col.id: self._select_filter("collection", cid),
            )
            btn._collection_id = col.id  # type: ignore[attr-defined]
            btn.grid(row=idx, column=0, padx=2, pady=2, sticky="ew")

        self._update_button_styles()

    def _on_add_collection(self) -> None:
        name = simpledialog.askstring("Yeni Koleksiyon", "Koleksiyon adı:")
        if name is None:
            return
        try:
            new_id = self.library_service.create_collection(name)
            self.refresh()
            self._select_filter("collection", new_id)
        except ZoteroError as exc:
            messagebox.showwarning("Uyarı", str(exc))

    def _on_rename_collection(self) -> None:
        if self.active_mode != "collection" or self.active_collection_id is None:
            messagebox.showinfo("Bilgi", "Lütfen adını değiştirmek için bir koleksiyon seçin.")
            return
        new_name = simpledialog.askstring("Koleksiyonu Yeniden Adlandır", "Yeni ad:")
        if new_name is None:
            return
        try:
            self.library_service.rename_collection(self.active_collection_id, new_name)
            self.refresh()
        except ZoteroError as exc:
            messagebox.showwarning("Uyarı", str(exc))

    def _on_delete_collection(self) -> None:
        if self.active_mode != "collection" or self.active_collection_id is None:
            messagebox.showinfo("Bilgi", "Lütfen silmek için bir koleksiyon seçin.")
            return
        confirmed = messagebox.askyesno(
            "Koleksiyonu Sil",
            "Bu koleksiyon silinecek.\nİçindeki kaynaklar ana kütüphaneden silinmeyecektir. Devam edilsin mi?",
        )
        if not confirmed:
            return
        try:
            self.library_service.delete_collection(self.active_collection_id)
            self._select_filter("all", None)
            self.refresh()
        except ZoteroError as exc:
            messagebox.showerror("Hata", str(exc))