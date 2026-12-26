import logging
from pathlib import Path
from tkinter import TclError, filedialog

import customtkinter as ctk

from app.theme import BODY_FONT, PADDING, TITLE_FONT
from core.contracts import CitationServiceInterface
from core.exceptions import ValidationError, ZoteroError
from .service import CitationService

logger = logging.getLogger(__name__)
SUCCESS = ("#176b39", "#70dc98")
ERROR = ("#b42332", "#ff929b")
WARNING = ("#984400", "#ffb661")
SINGLE = "Single Citation"
LIST = "Bibliography"


class CitationFrame(ctk.CTkFrame):
    def __init__(self, parent, controller, service: CitationServiceInterface | None = None):
        super().__init__(parent)
        self.controller = controller
        self.service = service if service is not None else CitationService()
        self.ids = []
        self.content = ""
        self.grid_columnconfigure((0, 1), weight=1, uniform="column")
        self.grid_rowconfigure(4, weight=1)
        self._wide(ctk.CTkLabel(self, text="Citations & Bibliography", font=TITLE_FONT,
                                anchor="w"), 0)
        self.view = self._selector([SINGLE, LIST], 1)
        self.style = self._selector(["APA", "MLA", "IEEE"], 2)
        self.count = ctk.CTkLabel(self, text="", font=BODY_FONT, anchor="w")
        self.count.grid(row=3, column=0, sticky="ew", padx=(PADDING, 4))
        self.toggle = self._button("Add to List", self.toggle_selected, 3, 1)
        self.clear = self._button("Clear List", self.clear_list, 3, 1,
                                  fg_color="#d64545", hover_color="#b03636")
        self.preview = ctk.CTkTextbox(self, wrap="word", height=160, width=200, font=BODY_FONT)
        self._wide(self.preview, 4)
        self.copy = self._button("Copy", self.copy_text, 5, 0)
        self.save = self._button("Export TXT", self.save_text, 5, 1,
                                 fg_color="#2e9b4f", hover_color="#24803f")
        self.status = ctk.CTkLabel(self, text="", font=BODY_FONT, wraplength=245)
        self.normal_color = self.status.cget("text_color")
        self._wide(self.status, 6)
        self.unsubscribe = controller.subscribe(self.refresh)
        self.refresh()

    def _wide(self, widget, row):
        widget.grid(row=row, column=0, columnspan=2, sticky="nsew", padx=PADDING, pady=4)

    def _selector(self, values, row):
        selector = ctk.CTkSegmentedButton(self, values=values, font=BODY_FONT,
                                          command=lambda _: self.refresh())
        selector.set(values[0])
        self._wide(selector, row)
        return selector

    def _button(self, text, command, row, column, **colors):
        button = ctk.CTkButton(self, text=text, command=command, width=115,
                               font=BODY_FONT, **colors)
        spacing = (PADDING, 4) if column == 0 else (4, PADDING)
        button.grid(row=row, column=column, sticky="ew", padx=spacing, pady=5)
        return button

    def _message(self, text, color=None):
        self.status.configure(text=text, text_color=color or self.normal_color)

    def destroy(self):
        self.unsubscribe()
        super().destroy()

    def toggle_selected(self):
        key = self.controller.state.selected_reference_id
        if key is not None:
            if key in self.ids:
                self.ids.remove(key)
            else:
                self.ids.append(key)
        self.refresh()

    def clear_list(self):
        self.ids.clear()
        self.refresh()

    def refresh(self):
        self.content = ""
        showing_list = self.view.get() == LIST
        self.toggle.grid_remove()
        self.clear.grid_remove()
        if showing_list:
            self.clear.grid()
        else:
            self.toggle.grid()
        self.toggle.configure(state="disabled")
        self.clear.configure(state="disabled")
        self.count.configure(text="")
        try:
            # Re-read selected IDs so edits and deletions are visible immediately.
            items = {key: self.controller.references.get(key) for key in self.ids}
            self.ids = [key for key, ref in items.items() if ref is not None]
            self.count.configure(text=f"In list: {len(self.ids)}")
            style = self.style.get().lower()
            if showing_list:
                if self.ids:
                    self.clear.configure(state="normal")
                    refs = [items[key] for key in self.ids]
                    self.content = self.service.generate_bibliography(refs, style)
                    self._message("In order added" if style == "ieee" else "Alphabetical order")
                else:
                    self._message("Add references from Single Citation.", WARNING)
            else:
                current = self.controller.selected_reference()
                if current:
                    included = current.id in self.ids
                    self.toggle.configure(text="Remove from List" if included else "Add to List",
                                          state="normal")
                    self.content = self.service.generate(current, style)
                    self._message("In bibliography" if included else "Selected reference")
                else:
                    self._message("Select a reference to preview it.", WARNING)
        except ZoteroError as error:
            self._message(str(error), ERROR)
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", self.content)
        self.preview.configure(state="disabled")
        for button in (self.copy, self.save):
            button.configure(state="normal" if self.content else "disabled")

    def copy_text(self):
        try:
            self.clipboard_clear()
            self.clipboard_append(self.content)
            self._message("Copied to clipboard.", SUCCESS)
        except TclError:
            logger.exception("Clipboard copy failed")
            self._message("Could not access the clipboard. Try again.", ERROR)

    def save_text(self):
        try:
            prefix = "bibliography" if self.view.get() == LIST else "citation"
            path = filedialog.asksaveasfilename(
                parent=self, title="Export TXT", defaultextension=".txt",
                initialfile=f"{prefix}_{self.style.get()}.txt", filetypes=[("Text files", "*.txt")])
            if path:
                self.service.export_txt(self.content, Path(path))
                self._message("TXT file saved.", SUCCESS)
        except ValidationError as error:
            self._message(str(error), WARNING)
        except ZoteroError as error:
            self._message(str(error), ERROR)
        except TclError:
            logger.exception("Could not open the save dialog")
            self._message("Could not open the save dialog.", ERROR)
