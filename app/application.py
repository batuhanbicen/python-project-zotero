"""Masaüstü penceresi. Tüm paneller aynı controller üzerinden seçim yapar."""
import customtkinter as ctk

from app.controller import AppController
from app.demo_list import DemoReferenceList
from app.placeholder import ModulePlaceholder
from app.theme import (APPEARANCE_MODE, COLOR_THEME, WINDOW_SIZE, MIN_SIZE, FONT,
                       ACCENT, BLUE, CANVAS, FIELD, HOVER, INK, LINE, MUTED, PAPER, style_tables)
from modules.references.ui import ReferenceFrame
from modules.library.ui import LibraryFrame
from modules.attachments.ui import AttachmentFrame
from modules.citations.ui import CitationFrame
from modules.integration.ui import IntegrationFrame


class Application(ctk.CTk):
    def __init__(self, controller: AppController):
        ctk.set_appearance_mode(APPEARANCE_MODE)
        ctk.set_default_color_theme(COLOR_THEME)
        super().__init__(fg_color=CANVAS)
        self.controller = controller
        self.title("Mini Zotero")
        self.geometry(WINDOW_SIZE)
        self.minsize(*MIN_SIZE)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._toolbar()

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=14, pady=14)
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)
        self._inspector(body)
        # Kişi 2'nin modülü geldiğinde kendi araması ve yan menüsü devreye girer.
        if issubclass(LibraryFrame, ModulePlaceholder):
            self.library = DemoReferenceList(body, controller, title="Kütüphanem", sidebar=True)
            self.panel.on_favorite = lambda: self.library.filter_by(self.library.group)
            self.search = self.library.build_search(self.header)
            self.search.grid(row=0, column=1, sticky="ew", padx=(0, 26), pady=14)
            self.bind("<Control-f>", lambda _: self.library.focus_search())
            self.library.tree.bind("<Double-1>", self._edit_row)
            self.library.tree.bind("<Return>", lambda _: self.panel.edit())
            self.library.tree.bind("<Delete>", lambda _: self.panel.delete())
        else:
            self.library = LibraryFrame(body, controller)
        self.library.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.panel.on_saved = self._after_save
        self.bind("<Control-n>", lambda _: self.panel.add())
        self._update_theme()

    def _toolbar(self):
        self.header = bar = ctk.CTkFrame(self, corner_radius=0, fg_color=PAPER)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_columnconfigure(1, weight=1)
        brand = ctk.CTkFrame(bar, fg_color="transparent")
        brand.grid(row=0, column=0, padx=(20, 36), pady=14)
        mark = ctk.CTkFrame(brand, width=36, height=36, corner_radius=9, fg_color=BLUE)
        mark.pack(side="left")
        for x, h in [(8, 15), (16, 22), (24, 18)]:
            ctk.CTkFrame(mark, width=4, height=h, fg_color="white", corner_radius=1).place(
                relx=x/36, rely=(28-h)/36)
        ctk.CTkLabel(brand, text="Mini Zotero", font=(FONT, 20, "bold"),
                     text_color=INK).pack(side="left", padx=(10, 0))
        self.theme_button = ctk.CTkButton(bar, text="", width=100, height=36,
                                          fg_color=FIELD, text_color=INK, hover_color=LINE,
                                          command=self.toggle_theme)
        self.theme_button.grid(row=0, column=2, padx=(0, 12))
        ctk.CTkButton(bar, text="＋  Yeni kaynak", font=(FONT, 13, "bold"), width=142, height=36,
                      fg_color=BLUE, hover_color=HOVER, text_color="white",
                      command=lambda: self.panel.add()).grid(row=0, column=3, padx=(0, 20))

    def _inspector(self, body):
        right = ctk.CTkFrame(body, fg_color=PAPER, corner_radius=10, width=366)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_propagate(False)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        tabs = ctk.CTkFrame(right, fg_color="transparent")
        tabs.grid(row=0, column=0, sticky="ew", padx=10, pady=(9, 4))
        self.pages, self.tab_buttons = {}, {}
        for name, frame in (("Bilgi", ReferenceFrame), ("PDF ve notlar", AttachmentFrame),
                            ("Kaynakça", CitationFrame), ("DOI", IntegrationFrame)):
            if issubclass(frame, ModulePlaceholder):
                continue
            col = len(self.pages)
            tabs.grid_columnconfigure(col, weight=1)
            button = ctk.CTkButton(tabs, text=name, width=48, height=35, corner_radius=6,
                                   font=(FONT, 13, "bold"), hover_color=FIELD,
                                   command=lambda key=name: self.show_tab(key))
            button.grid(row=0, column=col, sticky="ew")
            rule = ctk.CTkFrame(tabs, height=2, corner_radius=0)
            rule.grid(row=1, column=col, sticky="ew", pady=(5, 0))
            self.tab_buttons[name] = (button, rule)
            page = ctk.CTkScrollableFrame(right, fg_color="transparent", scrollbar_button_color=LINE)
            self.pages[name] = page
            if frame is ReferenceFrame:
                self.panel = frame(page, self.controller, embedded=True)
                self.panel.pack(fill="x", padx=(8, 0))
            else:
                widget = frame(page, self.controller)
                widget.configure(fg_color=PAPER)
                widget.pack(fill="x", padx=(5, 0))
        self.show_tab("Bilgi")

    def show_tab(self, name):
        for key, page in self.pages.items():
            active = key == name
            button, rule = self.tab_buttons[key]
            button.configure(text_color=ACCENT if active else MUTED, fg_color="transparent")
            rule.configure(fg_color=ACCENT if active else LINE)
            if active:
                page.grid(row=1, column=0, sticky="nsew", pady=(0, 8))
            else:
                page.grid_forget()

    def _after_save(self):
        if isinstance(self.library, DemoReferenceList):
            self.library.reveal_saved()
        self.show_tab("Bilgi")

    def _edit_row(self, event):
        if self.library.tree.identify_row(event.y):
            self.panel.edit()

    def toggle_theme(self):
        ctk.set_appearance_mode("Light" if ctk.get_appearance_mode() == "Dark" else "Dark")
        self._update_theme()

    def _update_theme(self):
        self.theme_button.configure(text="Açık tema" if ctk.get_appearance_mode() == "Dark" else "Koyu tema")
        style_tables(self)
