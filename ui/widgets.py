"""Widgets próprios: rótulo com quebra automática, barra de IMC e gráfico."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from core.imc import FAIXAS
from . import tema


class RotuloQuebra(ttk.Label):
    """Label que ajusta o wraplength à largura do container (evita texto cortado)."""

    def __init__(self, master, margem: int = 0, **kw):
        super().__init__(master, justify="left", **kw)
        self._margem = margem
        master.bind("<Configure>", self._ajustar, add="+")

    def _ajustar(self, evento):
        self.configure(wraplength=max(120, evento.width - self._margem))


class BarraIMC(tk.Canvas):
    """Barra segmentada pelas faixas da OMS com marcador na posição do IMC."""

    MIN, MAX = 15.0, 45.0
    MARGEM = 14

    def __init__(self, master):
        super().__init__(master, height=64, bg=tema.BG, highlightthickness=0)
        self._imc: float | None = None
        self.bind("<Configure>", lambda _e: self._desenhar())

    def definir(self, imc: float | None) -> None:
        self._imc = imc
        self._desenhar()

    def _x(self, valor: float, largura: int) -> float:
        v = min(max(valor, self.MIN), self.MAX)
        return self.MARGEM + (v - self.MIN) / (self.MAX - self.MIN) * (largura - 2 * self.MARGEM)

    def _desenhar(self) -> None:
        self.delete("all")
        w = self.winfo_width()
        if w < 60:
            return
        y0, y1 = 26, 42
        limites = [self.MIN] + [f.maximo for f in FAIXAS[:-1]] + [self.MAX]
        for faixa, a, b in zip(FAIXAS, limites[:-1], limites[1:]):
            self.create_rectangle(self._x(a, w), y0, self._x(b, w), y1, fill=faixa.cor, outline="")
        for lim in limites[1:-1]:
            self.create_text(self._x(lim, w), y1 + 11, text=f"{lim:g}",
                             fill=tema.TEXTO_SEC, font=tema.fonte(8))
        if self._imc is not None:
            mx = self._x(self._imc, w)
            self.create_polygon(mx - 7, y0 - 14, mx + 7, y0 - 14, mx, y0 - 2,
                                fill=tema.TEXTO, outline=tema.BG)
            self.create_line(mx, y0 - 2, mx, y1, fill=tema.TEXTO, width=2)


class GraficoProjecao(tk.Canvas):
    """Linha peso × semanas, com a faixa de peso normal sombreada ao fundo."""

    def __init__(self, master):
        super().__init__(master, height=280, bg=tema.PAINEL, highlightthickness=0)
        self._pontos: list[tuple[int, float]] = []
        self._faixa: tuple[float, float] | None = None
        self.bind("<Configure>", lambda _e: self._desenhar())

    def definir(self, pontos, faixa_saudavel) -> None:
        self._pontos, self._faixa = list(pontos), faixa_saudavel
        self._desenhar()

    def _desenhar(self) -> None:
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if not self._pontos or w < 140 or h < 120:
            return
        ml, mr, mt, mb = 52, 22, 22, 40
        pesos = [p for _, p in self._pontos]
        vmin, vmax = min(pesos), max(pesos)
        pad = max(1.0, (vmax - vmin) * 0.25)
        vmin, vmax = vmin - pad, vmax + pad
        smax = self._pontos[-1][0] or 1

        def X(s): return ml + s / smax * (w - ml - mr)
        def Y(v): return mt + (vmax - v) / (vmax - vmin) * (h - mt - mb)

        if self._faixa:
            a, b = max(self._faixa[0], vmin), min(self._faixa[1], vmax)
            if a < b:
                self.create_rectangle(ml, Y(b), w - mr, Y(a), fill=tema.FAIXA_SAUDAVEL, outline="")
                sobe = self._pontos[-1][1] > self._pontos[0][1]
                self.create_text(ml + 8, (Y(b) + 10) if sobe else (Y(a) - 10),
                                 text="faixa de peso normal", anchor="w",
                                 fill=tema.OK, font=tema.fonte(8))
        casas = 1 if (vmax - vmin) < 8 else 0
        for i in range(5):
            v = vmin + (vmax - vmin) * i / 4
            self.create_line(ml, Y(v), w - mr, Y(v), fill=tema.BORDA)
            self.create_text(ml - 8, Y(v), text=f"{v:.{casas}f}".replace(".", ","),
                             anchor="e", fill=tema.TEXTO_SEC, font=tema.fonte(8))
        n = min(6, smax)
        for i in range(n + 1):
            s = round(i * smax / n)
            self.create_text(X(s), h - mb + 16, text=f"sem {s}",
                             fill=tema.TEXTO_SEC, font=tema.fonte(8))
        coords = [c for s, p in self._pontos for c in (X(s), Y(p))]
        if len(coords) >= 4:
            self.create_line(*coords, fill=tema.DESTAQUE, width=3)
        for s, p in (self._pontos[0], self._pontos[-1]):
            self.create_oval(X(s) - 5, Y(p) - 5, X(s) + 5, Y(p) + 5,
                             fill=tema.DESTAQUE, outline=tema.TEXTO, width=2)
