"""Composition root for the five modules. Currently uses sample data only."""
import customtkinter as ctk

from app.controller import AppController
from app.demo_list import DemoReferenceList
from app.theme import APPEARANCE_MODE, COLOR_THEME, WINDOW_SIZE, MIN_SIZE, PADDING, TITLE_FONT
from modules.references.ui import ReferenceFrame
from modules.library.ui import LibraryFrame
from modules.attachments.ui import AttachmentFrame
from modules.citations.ui import CitationFrame
from modules.integration.ui import IntegrationFrame


class Application(ctk.CTk):
    def __init__(self, controller: AppController):
        ctk.set_appearance_mode(APPEARANCE_MODE)
        ctk.set_default_color_theme(COLOR_THEME)
        super().__init__()
        self.controller = controller
        self.title("Mini Zotero | Foundation demo")
        self.geometry(WINDOW_SIZE)
        self.minsize(*MIN_SIZE)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self)
        header.grid(row=0, column=0, sticky="ew", padx=PADDING, pady=PADDING)
        ctk.CTkLabel(header, text="Mini Zotero", font=TITLE_FONT).pack(side="left", padx=PADDING, pady=PADDING)
        ctk.CTkLabel(header, text="FOUNDATION | Sample data only | Features not implemented").pack(side="right", padx=PADDING)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=PADDING)
        body.grid_columnconfigure(0, weight=1, minsize=220)
        body.grid_columnconfigure(1, weight=3, minsize=350)
        body.grid_columnconfigure(2, weight=2, minsize=320)
        body.grid_rowconfigure(0, weight=1)

        LibraryFrame(body, controller).grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        # Person 2 replaces DemoReferenceList with the final ReferenceListFrame.
        DemoReferenceList(body, controller).grid(row=0, column=1, sticky="nsew", padx=6)
        right = ctk.CTkScrollableFrame(body)
        right.grid(row=0, column=2, sticky="nsew", padx=(6, 0))
        for frame_type in (ReferenceFrame, AttachmentFrame, CitationFrame, IntegrationFrame):
            frame_type(right, controller).pack(fill="x", pady=5)
        self.status = ctk.CTkLabel(self, text="")
        self.status.grid(row=2, column=0, sticky="w", padx=PADDING, pady=PADDING)
        controller.subscribe(self.refresh_status)
        self.refresh_status()

    def refresh_status(self):
        count = len(self.controller.references.get_all())
        self.status.configure(text=f"{count} sample references | Select a row to test shared state")
