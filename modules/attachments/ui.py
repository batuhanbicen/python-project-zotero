"""Attachment and note panel for the selected reference (Person 3).

The frame only talks to AttachmentService; it never runs SQL or touches files
directly. Errors from the service (ZoteroError) are shown to the user.
"""
import logging
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

from app.controller import AppController
from app.theme import BODY_FONT, PADDING, TITLE_FONT
from core.exceptions import ZoteroError
from core.models import Note
from modules.attachments.formatting import format_file_size, note_preview

logger = logging.getLogger(__name__)

SECTION_FONT = (BODY_FONT[0], 14, "bold")
SUCCESS_COLOR = "#2e9b4f"
ERROR_COLOR = "#d64545"
WARNING_COLOR = "#e08a1e"
DIALOG_TITLE = "Attachments & Notes"


def build_default_service():
    """Service on the application's database and data/attachments folder."""
    from modules.attachments.service import AttachmentService
    from modules.references.database import DatabaseManager

    return AttachmentService(DatabaseManager())


class AttachmentFrame(ctk.CTkFrame):
    def __init__(self, parent, controller: AppController, service=None):
        super().__init__(parent)
        self.controller = controller
        # Priority: explicit argument, then a service set by the composition root, then default.
        self.service = service or getattr(controller, "attachments", None) or build_default_service()
        self._reference_id: int | None = None
        self._editing_note_id: int | None = None
        self.grid_columnconfigure(0, weight=1)
        self._build_header()
        self._build_attachment_section()
        self._build_note_section()
        self.status_label = ctk.CTkLabel(self, text="", wraplength=320, justify="left", anchor="w")
        self.status_label.grid(row=6, column=0, sticky="ew", padx=PADDING, pady=(4, PADDING))
        self._unsubscribe = controller.subscribe(self.refresh)
        self.refresh()

    # ---- layout ------------------------------------------------------------

    def _build_header(self) -> None:
        ctk.CTkLabel(self, text=DIALOG_TITLE, font=TITLE_FONT).grid(
            row=0, column=0, sticky="w", padx=PADDING, pady=(PADDING, 2))
        self.reference_label = ctk.CTkLabel(self, text="", wraplength=320, justify="left", anchor="w")
        self.reference_label.grid(row=1, column=0, sticky="ew", padx=PADDING, pady=(0, 6))

    def _build_attachment_section(self) -> None:
        ctk.CTkLabel(self, text="PDF attachments", font=SECTION_FONT).grid(
            row=2, column=0, sticky="w", padx=PADDING, pady=(6, 2))
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.grid(row=3, column=0, sticky="ew", padx=PADDING)
        box.grid_columnconfigure(0, weight=1)

        self.attachment_tree = self._make_tree(box, ("name", "size"), height=4)
        self.attachment_tree.heading("name", text="File")
        self.attachment_tree.heading("size", text="Size")
        self.attachment_tree.column("name", width=220, minwidth=80, stretch=True)
        self.attachment_tree.column("size", width=70, minwidth=50, stretch=False, anchor="e")
        self.attachment_tree.bind("<<TreeviewSelect>>", lambda _event: self._update_buttons())
        self.attachment_tree.bind("<Double-1>", lambda _event: self._open_selected())

        buttons = self._button_row(box, row=1)
        self.add_pdf_button = self._button(buttons, "Add PDF", self._add_pdf, 0)
        self.open_pdf_button = self._button(buttons, "Open", self._open_selected, 1)
        self.remove_pdf_button = self._button(buttons, "Remove", self._remove_selected, 2,
                                              fg_color=ERROR_COLOR, hover_color="#b03636")

    def _build_note_section(self) -> None:
        ctk.CTkLabel(self, text="Notes", font=SECTION_FONT).grid(
            row=4, column=0, sticky="w", padx=PADDING, pady=(8, 2))
        box = ctk.CTkFrame(self, fg_color="transparent")
        box.grid(row=5, column=0, sticky="ew", padx=PADDING)
        box.grid_columnconfigure(0, weight=1)

        self.note_tree = self._make_tree(box, ("note",), height=4)
        self.note_tree.heading("note", text="Note")
        self.note_tree.column("note", width=290, minwidth=80, stretch=True)
        self.note_tree.bind("<<TreeviewSelect>>", lambda _event: self._load_selected_note())

        self.editor_label = ctk.CTkLabel(box, text="", anchor="w")
        self.editor_label.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 2))
        self.note_text = ctk.CTkTextbox(box, height=80, wrap="word")
        self.note_text.grid(row=2, column=0, columnspan=2, sticky="ew")

        buttons = self._button_row(box, row=3)
        self.new_note_button = self._button(buttons, "New", self._new_note, 0)
        self.save_note_button = self._button(buttons, "Save", self._save_note, 1,
                                             fg_color=SUCCESS_COLOR, hover_color="#24803f")
        self.delete_note_button = self._button(buttons, "Delete", self._delete_note, 2,
                                               fg_color=ERROR_COLOR, hover_color="#b03636")

    @staticmethod
    def _make_tree(parent, columns: tuple[str, ...], height: int) -> ttk.Treeview:
        tree = ttk.Treeview(parent, columns=columns, show="headings", selectmode="browse", height=height)
        tree.grid(row=0, column=0, sticky="nsew")
        # Small requested height: sticky="ns" stretches it to the tree (default 200 px is too tall).
        scrollbar = ctk.CTkScrollbar(parent, command=tree.yview, height=20)
        scrollbar.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=scrollbar.set)
        return tree

    @staticmethod
    def _button_row(parent, row: int) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        frame.grid_columnconfigure((0, 1, 2), weight=1, uniform="buttons")
        return frame

    @staticmethod
    def _button(parent, text: str, command: Callable[[], None], column: int, **style) -> ctk.CTkButton:
        button = ctk.CTkButton(parent, text=text, command=command, width=80, **style)
        button.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 4, 0))
        return button

    # ---- refresh -----------------------------------------------------------

    def refresh(self) -> None:
        """Called by the controller after any selection or data change."""
        reference = self.controller.selected_reference()
        new_id = reference.id if reference else None
        if reference:
            self.reference_label.configure(text=f"Selected: {reference.title} (#{reference.id})")
        else:
            self.reference_label.configure(text="Select a reference to manage its PDFs and notes.")
        if new_id != self._reference_id:
            # Only reset the editor when the user moves to another reference,
            # so an unrelated refresh does not erase a note being typed.
            self._reference_id = new_id
            self._clear_editor()
            self._set_status("")
        self._reload_attachments()
        self._reload_notes()
        self._update_buttons()

    def _reload_attachments(self, select_id: int | None = None) -> None:
        keep = select_id if select_id is not None else self._selected_id(self.attachment_tree)
        self.attachment_tree.delete(*self.attachment_tree.get_children())
        if self._reference_id is None:
            return
        ok, attachments = self._call(self.service.get_attachments, self._reference_id, show_dialog=False)
        for item in attachments if ok else []:
            name = item.original_name
            if not self.service.file_exists(item):
                name += "  (file missing)"
            self.attachment_tree.insert("", "end", iid=str(item.id),
                                        values=(name, format_file_size(item.file_size)))
        self._restore_selection(self.attachment_tree, keep)

    def _reload_notes(self, select_id: int | None = None) -> None:
        keep = select_id if select_id is not None else self._editing_note_id
        self.note_tree.delete(*self.note_tree.get_children())
        if self._reference_id is None:
            return
        ok, notes = self._call(self.service.get_notes, self._reference_id, show_dialog=False)
        for note in notes if ok else []:
            self.note_tree.insert("", "end", iid=str(note.id), values=(note_preview(note.content),))
        self._restore_selection(self.note_tree, keep)

    def _update_buttons(self) -> None:
        has_reference = self._reference_id is not None
        has_attachment = self._selected_id(self.attachment_tree) is not None
        self._set_state(self.add_pdf_button, has_reference)
        self._set_state(self.open_pdf_button, has_attachment)
        self._set_state(self.remove_pdf_button, has_attachment)
        self._set_state(self.new_note_button, has_reference)
        self._set_state(self.save_note_button, has_reference)
        self._set_state(self.delete_note_button, self._editing_note_id is not None)
        self.note_text.configure(state="normal" if has_reference else "disabled")
        if self._editing_note_id is None:
            self.editor_label.configure(text="New note" if has_reference else "")
        else:
            self.editor_label.configure(text=f"Editing note #{self._editing_note_id}")

    # ---- PDF actions -------------------------------------------------------

    def _add_pdf(self) -> None:
        if self._reference_id is None:
            return
        path = filedialog.askopenfilename(
            parent=self, title="Select a PDF",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
        )
        if not path:  # dialog cancelled
            return
        ok, attachment = self._call(self.service.attach_pdf, self._reference_id, Path(path))
        if ok:
            self._reload_attachments(select_id=attachment.id)
            self._update_buttons()
            self._set_status(f"Attached {attachment.original_name}.", SUCCESS_COLOR)

    def _open_selected(self) -> None:
        attachment_id = self._selected_id(self.attachment_tree)
        if attachment_id is None:
            return
        ok, _ = self._call(self.service.open_attachment, attachment_id)
        if ok:
            self._set_status("Opening the PDF with your default reader.", SUCCESS_COLOR)

    def _remove_selected(self) -> None:
        attachment_id = self._selected_id(self.attachment_tree)
        if attachment_id is None:
            return
        name = self.attachment_tree.set(str(attachment_id), "name")
        if not messagebox.askyesno(
            DIALOG_TITLE,
            f"Remove '{name}' from this reference?\n\n"
            "The copy kept by Mini Zotero is deleted. Your original file is not changed.",
            parent=self,
        ):
            return
        ok, _ = self._call(self.service.remove_attachment, attachment_id)
        # Reload even after an error: the link may be gone even if the file could not be deleted.
        self._reload_attachments()
        self._update_buttons()
        if ok:
            self._set_status(f"Removed {name}.", SUCCESS_COLOR)

    # ---- note actions ------------------------------------------------------

    def _load_selected_note(self) -> None:
        note_id = self._selected_id(self.note_tree)
        if note_id is None or note_id == self._editing_note_id:
            return  # nothing new selected; keep what is in the editor
        ok, note = self._call(self.service.get_note, note_id, show_dialog=False)
        if not ok or note is None:
            return
        self._editing_note_id = note.id
        self._set_editor_text(note.content)
        self._update_buttons()

    def _new_note(self) -> None:
        self._clear_editor()
        self._update_buttons()
        self.note_text.focus_set()

    def _save_note(self) -> None:
        if self._reference_id is None:
            return
        content = self.note_text.get("1.0", "end-1c")
        if self._editing_note_id is None:
            ok, note = self._call(self.service.add_note, self._reference_id, content)
            if not ok:
                return
            self._editing_note_id = note.id
            message = "Note added."
        else:
            note = Note(reference_id=self._reference_id, content=content, id=self._editing_note_id)
            ok, _ = self._call(self.service.update_note, note)
            if not ok:
                return
            message = "Note saved."
        self._reload_notes(select_id=self._editing_note_id)
        self._update_buttons()
        self._set_status(message, SUCCESS_COLOR)

    def _delete_note(self) -> None:
        if self._editing_note_id is None:
            return
        if not messagebox.askyesno(DIALOG_TITLE, "Delete the selected note?", parent=self):
            return
        ok, _ = self._call(self.service.delete_note, self._editing_note_id)
        self._clear_editor()
        self._reload_notes()
        self._update_buttons()
        if ok:
            self._set_status("Note deleted.", SUCCESS_COLOR)

    # ---- helpers -----------------------------------------------------------

    def _call(self, function, *args, show_dialog: bool = True):
        """Run a service call; return (True, result) or (False, None) after reporting the error."""
        try:
            return True, function(*args)
        except ZoteroError as exc:
            message = str(exc) or exc.__class__.__name__
        except Exception:
            logger.exception("Unexpected error in the attachment panel")
            message = "An unexpected error occurred. Details were written to data/logs/app.log."
        self._set_status(message, ERROR_COLOR)
        if show_dialog:
            messagebox.showerror(DIALOG_TITLE, message, parent=self)
        return False, None

    def _clear_editor(self) -> None:
        self._editing_note_id = None
        if self.note_tree.selection():
            self.note_tree.selection_remove(*self.note_tree.selection())
        self._set_editor_text("")

    def _set_editor_text(self, text: str) -> None:
        self.note_text.configure(state="normal")
        self.note_text.delete("1.0", "end")
        self.note_text.insert("1.0", text)

    def _set_status(self, text: str, color: str | None = None) -> None:
        self.status_label.configure(text=text, text_color=color or WARNING_COLOR)

    @staticmethod
    def _selected_id(tree: ttk.Treeview) -> int | None:
        selection = tree.selection()
        return int(selection[0]) if selection else None

    @staticmethod
    def _restore_selection(tree: ttk.Treeview, item_id: int | None) -> None:
        if item_id is not None and tree.exists(str(item_id)):
            tree.selection_set(str(item_id))
            tree.see(str(item_id))

    @staticmethod
    def _set_state(button: ctk.CTkButton, enabled: bool) -> None:
        button.configure(state="normal" if enabled else "disabled")

    def destroy(self):
        self._unsubscribe()
        super().destroy()
