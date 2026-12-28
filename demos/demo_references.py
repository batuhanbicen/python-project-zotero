"""Kişi 1 demosu. Kendi geçici SQLite dosyasında çalışır."""
from pathlib import Path
from tempfile import TemporaryDirectory

import customtkinter as ctk

from app.controller import AppController
from app.demo_list import DemoReferenceList
from app.theme import COLOR_THEME, MIN_SIZE, PADDING
from core.sample_data import build_demo_repository
from modules.references.database import DatabaseManager
from modules.references.form import BLUE, FONT, MUTED
from modules.references.repository import ReferenceRepository
from modules.references.service import ReferenceService
from modules.references.ui import ReferenceFrame


class ReferenceDemo(ctk.CTk):
    def __init__(self, service):
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme(COLOR_THEME)
        super().__init__(fg_color="#eff3f9")
        self.title("Mini Zotero  •  Kaynak yönetimi")
        self.geometry("1120x700")
        self.minsize(*MIN_SIZE)
        self.controller = AppController(service)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, minsize=368)
        self.grid_rowconfigure(1, weight=1)
        header = ctk.CTkFrame(self, corner_radius=0, fg_color="white")
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        mark = ctk.CTkCanvas(header, width=34, height=34, bg="white", highlightthickness=0)
        mark.pack(side="left", padx=(22, 10), pady=18)
        for x, h, color in [(2, 22, BLUE), (11, 29, "#123e9f"), (20, 24, "#61a0ff")]:
            mark.create_line(x+3, 31, x+3+(6 if x==20 else 0), 31-h, width=6, fill=color)
        ctk.CTkLabel(header, text="Mini Zotero", font=(FONT, 21, "bold"),
                     text_color="#182e50").pack(side="left")
        ctk.CTkLabel(header, text="Geçici demo   •   Kapanınca sıfırlanır", text_color=MUTED,
                     font=(FONT, 13)).pack(side="right", padx=24)

        self.library = DemoReferenceList(self, self.controller, title="Kütüphanem")
        self.library.grid(row=1, column=0, sticky="nsew", padx=(20, PADDING), pady=18)
        self.tree = self.library.tree
        right = ctk.CTkScrollableFrame(self, fg_color="white", corner_radius=10, width=326,
                                       scrollbar_button_color="#d8e0ed")
        right.grid(row=1, column=1, sticky="nsew", padx=(0, 20), pady=18)
        self.panel = ReferenceFrame(right, self.controller)
        self.panel.pack(fill="x", padx=(6, 0))
        self.tree.bind("<Double-1>", self._open_row)
        self.bind("<Control-n>", lambda _: self.panel.add())
        rows = service.get_all()
        self.controller.on_reference_selected(rows[1].id if len(rows) > 1 else None)

    def _open_row(self, event):
        if self.tree.identify_row(event.y):
            self.panel.edit()


def create_demo(path: Path) -> ReferenceDemo:
    db = DatabaseManager(path)
    db.initialize()
    service = ReferenceService(ReferenceRepository(db))
    for item in build_demo_repository().get_all():
        item.id = None
        service.add(item)
    return ReferenceDemo(service)


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        create_demo(Path(directory) / "demo.db").mainloop()
