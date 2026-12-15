"""Run any one frame without loading the other four modules."""
from app.controller import AppController
from core.sample_data import build_demo_repository


def run_demo(frame_type, title: str) -> None:
    import customtkinter as ctk
    from app.demo_list import DemoReferenceList

    controller = AppController(build_demo_repository())
    window = ctk.CTk()
    window.title(f"Mini Zotero | Independent demo | {title}")
    window.geometry("900x600")
    window.grid_columnconfigure(0, weight=1)
    window.grid_columnconfigure(1, weight=1)
    window.grid_rowconfigure(0, weight=1)
    DemoReferenceList(window, controller).grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
    frame_type(window, controller).grid(row=0, column=1, sticky="nsew", padx=8, pady=8)
    window.mainloop()
