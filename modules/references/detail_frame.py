"""Kaynak künyesi. Uzun başlık ve özetler panel genişliğine göre sarılır."""
import customtkinter as ctk

from app.theme import BODY_FONT, FONT, INK, LINE, MUTED
from core.models import Reference


class ReferenceDetailFrame(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self._labels = []
        self._current = None
        self.bind("<Configure>", self._resize)

    def _resize(self, event):
        for label, inset in self._labels:
            label.configure(wraplength=max(120, self._reverse_widget_scaling(event.width) - inset))

    def _label(self, parent, value, font=BODY_FONT, color=INK, inset=6):
        label = ctk.CTkLabel(parent, text=value, font=font, height=20, anchor="w", justify="left",
                             text_color=color, wraplength=285-inset)
        self._labels.append((label, inset))
        return label

    def show(self, ref: Reference | None):
        if self._labels and self._current == ref:
            return
        self._current = ref
        for widget in self.winfo_children():
            widget.destroy()
        self._labels.clear()
        if ref is None:
            self._label(self, "Kaynak bilgisi", (FONT, 18, "bold")).pack(fill="x")
            self._label(self, "Ayrıntıları görüntülemek için kütüphaneden bir kaynak seç.",
                        color=MUTED).pack(fill="x", pady=(8, 0))
            return
        self._label(self, ref.title, (FONT, 22, "bold")).pack(fill="x")
        if ref.authors:
            self._label(self, ", ".join(ref.authors), (FONT, 14), MUTED).pack(fill="x", pady=(6, 0))
        ctk.CTkFrame(self, height=1, fg_color=LINE).pack(fill="x", pady=(19, 13))
        for label, value in (("Yayın yılı", ref.year), ("Dergi", ref.journal),
                             ("Yayınevi", ref.publisher), ("Cilt", ref.volume),
                             ("Sayı", ref.issue), ("Sayfalar", ref.pages),
                             ("DOI", ref.doi), ("URL", ref.url)):
            if value:
                row = ctk.CTkFrame(self, fg_color="transparent")
                row.pack(fill="x", pady=5)
                ctk.CTkLabel(row, text=label, font=BODY_FONT, text_color=MUTED,
                             anchor="w", width=92, height=20).pack(side="left", anchor="n")
                self._label(row, str(value), inset=98).pack(side="left", fill="x", expand=True)
        if ref.abstract:
            self._label(self, "Özet", (FONT, 14, "bold")).pack(fill="x", pady=(18, 6))
            self._label(self, ref.abstract, color=MUTED).pack(fill="x")
