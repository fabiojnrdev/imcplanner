"""Tema escuro consistente de ponta a ponta (ttk/clam)."""
from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

BG = "#1E1E1E"
PAINEL = "#2C2C2C"
CAMPO = "#383838"
BORDA = "#4D4D4D"
TEXTO = "#F2F2F2"
TEXTO_SEC = "#A8A8A8"
DESTAQUE = "#4C9AFF"
DESTAQUE_HOVER = "#6BAEFF"
DESTAQUE_PRESS = "#2F7DE0"
ERRO = "#FF6B6B"
OK = "#66BB6A"
FAIXA_SAUDAVEL = "#24402A"

FAMILIA = "TkDefaultFont"


def fonte(tamanho: int = 10, peso: str = "normal") -> tuple:
    return (FAMILIA, tamanho, peso)


def aplicar(root: tk.Tk) -> ttk.Style:
    global FAMILIA
    FAMILIA = tkfont.nametofont("TkDefaultFont").actual("family")
    root.configure(bg=BG)
    s = ttk.Style(root)
    s.theme_use("clam")

    s.configure(".", background=BG, foreground=TEXTO, fieldbackground=CAMPO,
                bordercolor=BORDA, lightcolor=BORDA, darkcolor=BORDA,
                troughcolor=PAINEL, focuscolor=DESTAQUE, font=fonte())
    s.configure("TFrame", background=BG)
    s.configure("Card.TFrame", background=PAINEL)
    s.configure("TLabel", background=BG, foreground=TEXTO)
    s.configure("Card.TLabel", background=PAINEL)
    s.configure("Sec.TLabel", foreground=TEXTO_SEC)
    s.configure("CardSec.TLabel", background=PAINEL, foreground=TEXTO_SEC)
    s.configure("Titulo.TLabel", font=fonte(18, "bold"))
    s.configure("Subtitulo.TLabel", font=fonte(13, "bold"))
    s.configure("Grande.TLabel", font=fonte(34, "bold"))
    s.configure("Categoria.TLabel", font=fonte(14, "bold"))
    s.configure("Erro.TLabel", foreground=ERRO)
    s.configure("Ok.TLabel", foreground=OK)
    s.configure("Etapa.TLabel", foreground=TEXTO_SEC)
    s.configure("EtapaAtiva.TLabel", foreground=DESTAQUE, font=fonte(10, "bold"))
    s.configure("EtapaOk.TLabel", foreground=OK)

    s.configure("TEntry", fieldbackground=CAMPO, foreground=TEXTO, insertcolor=TEXTO,
                padding=5, bordercolor=BORDA)
    s.map("TEntry", bordercolor=[("focus", DESTAQUE)],
          fieldbackground=[("disabled", PAINEL)],
          foreground=[("disabled", TEXTO_SEC)])

    s.configure("TCombobox", fieldbackground=CAMPO, background=CAMPO, foreground=TEXTO,
                arrowcolor=TEXTO, selectbackground=CAMPO, selectforeground=TEXTO, padding=5)
    s.map("TCombobox", fieldbackground=[("readonly", CAMPO)],
          foreground=[("readonly", TEXTO)],
          selectbackground=[("readonly", CAMPO)],
          selectforeground=[("readonly", TEXTO)],
          bordercolor=[("focus", DESTAQUE)],
          background=[("active", BORDA)])
    root.option_add("*TCombobox*Listbox.background", CAMPO)
    root.option_add("*TCombobox*Listbox.foreground", TEXTO)
    root.option_add("*TCombobox*Listbox.selectBackground", DESTAQUE)
    root.option_add("*TCombobox*Listbox.selectForeground", "#FFFFFF")

    s.configure("TButton", background=BORDA, foreground=TEXTO, padding=(16, 7),
                borderwidth=0, relief="flat")
    s.map("TButton",
          background=[("disabled", PAINEL), ("pressed", CAMPO), ("active", "#5E5E5E")],
          foreground=[("disabled", TEXTO_SEC)])
    s.configure("Accent.TButton", background=DESTAQUE, foreground="#FFFFFF",
                font=fonte(10, "bold"))
    s.map("Accent.TButton",
          background=[("disabled", BORDA), ("pressed", DESTAQUE_PRESS), ("active", DESTAQUE_HOVER)],
          foreground=[("disabled", TEXTO_SEC)])

    s.configure("TRadiobutton", background=BG, foreground=TEXTO,
                indicatorbackground=CAMPO, indicatorforeground=TEXTO, padding=3)
    s.map("TRadiobutton",
          background=[("active", BG)],
          indicatorcolor=[("selected", DESTAQUE), ("!selected", CAMPO)],
          foreground=[("disabled", BORDA)])

    s.configure("TNotebook", background=BG, bordercolor=BORDA, lightcolor=BG, darkcolor=BG,
                tabmargins=(0, 0, 0, 0))
    s.configure("TNotebook.Tab", background=PAINEL, foreground=TEXTO_SEC, padding=(16, 7),
                bordercolor=BORDA, lightcolor=PAINEL, darkcolor=PAINEL)
    s.map("TNotebook.Tab", background=[("selected", CAMPO), ("active", BORDA)],
          foreground=[("selected", TEXTO)])

    s.configure("Treeview", background=PAINEL, fieldbackground=PAINEL, foreground=TEXTO,
                rowheight=30, bordercolor=BORDA, borderwidth=0)
    s.map("Treeview", background=[("selected", DESTAQUE)],
          foreground=[("selected", "#FFFFFF")])
    s.configure("Treeview.Heading", background=CAMPO, foreground=TEXTO, relief="flat",
                padding=6, font=fonte(10, "bold"))
    s.map("Treeview.Heading", background=[("active", BORDA)])
    return s
