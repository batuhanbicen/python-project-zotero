"""DOI sorgulama ve dışa aktarma paneli (Kişi 5)."""
import logging
import queue
import threading
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from app.theme import PADDING, TITLE_FONT
from core.exceptions import DuplicateReferenceError, ZoteroError
from core.models import Reference
from modules.integration.service import IntegrationService

logger = logging.getLogger(__name__)

SUCCESS = ("#176b39", "#70dc98")
ERROR = ("#b42332", "#ff929b")


class IntegrationFrame(ctk.CTkFrame):
    def __init__(self, parent, controller, service: IntegrationService | None = None):
        super().__init__(parent)
        self.controller = controller
        self.service = service or IntegrationService()
        self.results = queue.Queue()
        self.reference = None  # Ön izlemedeki, henüz kaydedilmemiş kaynak
        self.after_id = None

        self._build_widgets()
        self.unsubscribe = controller.subscribe(self.refresh)
        self.refresh()

    # ---- Ekran ----

    def _build_widgets(self) -> None:
        self.grid_columnconfigure((0, 1), weight=1)

        title = ctk.CTkLabel(self, text="DOI ve Dışa Aktarma", font=TITLE_FONT)
        title.grid(row=0, column=0, columnspan=2, sticky="w", padx=PADDING, pady=PADDING)

        self.doi_entry = ctk.CTkEntry(self, placeholder_text="10.1038/nature12373")
        self.doi_entry.grid(row=1, column=0, sticky="ew", padx=PADDING, pady=4)
        self.search_button = ctk.CTkButton(self, text="Sorgula", command=self.search)
        self.search_button.grid(row=1, column=1, sticky="ew", padx=PADDING, pady=4)

        self.preview = ctk.CTkTextbox(self, height=150, wrap="word", state="disabled")
        self.preview.grid(row=2, column=0, columnspan=2, sticky="ew", padx=PADDING, pady=4)

        self.save_button = ctk.CTkButton(self, text="Kütüphaneye Kaydet", command=self.save)
        self.save_button.grid(row=3, column=0, columnspan=2, sticky="ew", padx=PADDING, pady=4)

        self.count_label = ctk.CTkLabel(self, text="")
        self.count_label.grid(row=4, column=0, columnspan=2, sticky="w", padx=PADDING)

        csv_button = ctk.CTkButton(self, text="CSV Aktar", command=self.export_csv)
        csv_button.grid(row=5, column=0, sticky="ew", padx=PADDING, pady=4)
        json_button = ctk.CTkButton(self, text="JSON Aktar", command=self.export_json)
        json_button.grid(row=5, column=1, sticky="ew", padx=PADDING, pady=4)

        self.message_label = ctk.CTkLabel(self, text="", wraplength=280, justify="left")
        self.message_label.grid(row=6, column=0, columnspan=2, sticky="w", padx=PADDING, pady=PADDING)

        self._show_preview(None)

    def refresh(self) -> None:
        """Kaynaklar değişince controller bu fonksiyonu çağırır."""
        count = len(self.controller.references.get_all())
        self.count_label.configure(text=f"Aktarılacak kaynak sayısı: {count}")

    def _show_message(self, text: str, color=None) -> None:
        normal_color = ctk.ThemeManager.theme["CTkLabel"]["text_color"]
        self.message_label.configure(text=text, text_color=color or normal_color)

    def _show_preview(self, reference: Reference | None) -> None:
        self.reference = reference
        text = ""
        if reference:
            text = (
                f"Başlık: {reference.title}\n"
                f"Yazarlar: {', '.join(reference.authors) or '-'}\n"
                f"Yıl: {reference.year or '-'}\n"
                f"Tür: {'Kitap' if reference.source_type == 'book' else 'Makale'}\n"
                f"Dergi: {reference.journal or '-'}\n"
                f"Yayıncı: {reference.publisher or '-'}\n"
                f"DOI: {reference.doi or '-'}"
            )
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", text)
        self.preview.configure(state="disabled")
        self.save_button.configure(state="normal" if reference else "disabled")

    # ---- DOI sorgulama ----

    def search(self) -> None:
        self._show_preview(None)
        self._show_message("Sorgulanıyor...")
        self.search_button.configure(state="disabled")

        doi = self.doi_entry.get()
        threading.Thread(target=self._fetch, args=(doi,), daemon=True).start()
        self.after_id = self.after(100, self._check_result)

    def _fetch(self, doi: str) -> None:
        """Arka planda çalışır. Ekrana dokunmaz, sonucu kuyruğa koyar."""
        try:
            self.results.put(self.service.fetch_metadata(doi))
        except ZoteroError as error:
            self.results.put(error)
        except Exception:
            logger.exception("DOI sorgusunda beklenmeyen hata")
            self.results.put(ZoteroError("Beklenmeyen bir hata oluştu."))

    def _check_result(self) -> None:
        """Ana thread'de çalışır. Sonuç gelene kadar 100 ms'de bir bakar."""
        try:
            result = self.results.get_nowait()
        except queue.Empty:
            self.after_id = self.after(100, self._check_result)
            return

        self.after_id = None
        self.search_button.configure(state="normal")
        if isinstance(result, ZoteroError):
            self._show_message(str(result), ERROR)
        else:
            self._show_preview(result)
            self._show_message("Bilgileri kontrol edip kaydedebilirsiniz.")

    # ---- Kaydetme ve dışa aktarma ----

    def save(self) -> None:
        try:
            self.controller.references.add(self.reference)
        except DuplicateReferenceError:
            self._show_message("Bu DOI kütüphanede zaten var.", ERROR)
            return
        except ZoteroError as error:
            self._show_message(str(error), ERROR)
            return

        self._show_preview(None)
        self.controller.on_reference_changed()
        self._show_message("Kaynak kaydedildi.", SUCCESS)

    def export_csv(self) -> None:
        self._export(self.service.export_csv, ".csv")

    def export_json(self) -> None:
        self._export(self.service.export_json, ".json")

    def _export(self, export_function, extension: str) -> None:
        path = filedialog.asksaveasfilename(
            parent=self,
            initialfile=f"kaynaklar{extension}",
            defaultextension=extension,
            filetypes=[(f"{extension[1:].upper()} dosyası", f"*{extension}")],
        )
        if not path:  # Kullanıcı pencereyi iptal etti
            return

        try:
            export_function(self.controller.references.get_all(), Path(path))
            self._show_message("Dosya kaydedildi.", SUCCESS)
        except ZoteroError as error:
            self._show_message(str(error), ERROR)

    def destroy(self) -> None:
        self.unsubscribe()
        if self.after_id is not None:
            self.after_cancel(self.after_id)
        super().destroy()