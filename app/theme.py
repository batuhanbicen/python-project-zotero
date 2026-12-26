WINDOW_SIZE = "1280x800"
MIN_SIZE = (1000, 650)
APPEARANCE_MODE = "System"
COLOR_THEME = "blue"
PADDING = 12
TITLE_FONT = ("Segoe UI", 18, "bold")
BODY_FONT = ("Segoe UI", 13)


# Birinci renk açık, ikinci renk koyu temada kullanılır.
FONT = BODY_FONT[0]
CANVAS = ("#f0f3f8", "#111620")
PAPER = ("#ffffff", "#1a2130")
FIELD = ("#f5f7fb", "#222c3d")
LINE = ("#dfe5ee", "#334057")
INK = ("#17273f", "#edf2fd")
MUTED = ("#52647c", "#afbdd4")
ACCENT = ("#2157c7", "#91baff")
TINT = ("#e6efff", "#253f69")
BLUE = "#285ed6"
HOVER = "#1c4fb7"
ERROR = ("#b4293f", "#ff9da5")
GOLD = ("#915500", "#ffce68")


def style_tables(window):
    """ttk tablolarını CustomTkinter ile aynı renk ve ölçekte göster."""
    from tkinter import ttk
    import customtkinter as ctk

    index = int(ctk.get_appearance_mode() == "Dark")
    style = ttk.Style(window)
    if style.theme_use() != "clam":
        style.theme_use("clam")
    scale = window.winfo_fpixels("1i") / 96 if window.tk.call("tk", "windowingsystem") == "win32" else 1
    for name, height in (("Treeview", 30), ("Demo.Treeview", 46)):
        style.configure(name, font=(FONT, -round(13*scale)), rowheight=round(height*scale),
                        background=PAPER[index], fieldbackground=PAPER[index], foreground=INK[index],
                        borderwidth=0, bordercolor=PAPER[index], lightcolor=PAPER[index],
                        darkcolor=PAPER[index], indent=0)
        style.map(name, background=[("selected", TINT[index])], foreground=[("selected", ACCENT[index])])
        heading = name + ".Heading"
        style.configure(heading, font=(FONT, -round(12*scale), "bold"), relief="flat",
                        borderwidth=0, background=FIELD[index], foreground=MUTED[index],
                        padding=(5, round(10*scale)))
        style.map(heading, background=[("active", LINE[index])])
