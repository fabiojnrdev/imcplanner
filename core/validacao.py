"""Conversão e formatação de números no padrão brasileiro (vírgula decimal)."""
from __future__ import annotations

import math


def parse_numero(texto: str, rotulo: str) -> float:
    """Converte '70,5' ou '70.5' em float. `rotulo` ex.: 'o peso'."""
    t = texto.strip().replace(",", ".")
    if not t:
        raise ValueError(f"Informe {rotulo}.")
    try:
        valor = float(t)
    except ValueError:
        raise ValueError(f"Valor inválido para {rotulo}: use apenas números.") from None
    if not math.isfinite(valor):
        raise ValueError(f"Valor inválido para {rotulo}: use apenas números.")
    return valor


def parse_inteiro(texto: str, rotulo: str) -> int:
    valor = parse_numero(texto, rotulo)
    if valor != int(valor):
        raise ValueError(f"{rotulo.capitalize()} deve ser um número inteiro.")
    return int(valor)


def parse_altura(texto: str) -> float:
    """Aceita '1,75', '1.75' ou '175' (interpretado como centímetros). Retorna metros."""
    valor = parse_numero(texto, "a altura")
    return valor / 100 if valor >= 3 else valor


def formatar(valor: float, casas: int = 1, sinal: bool = False) -> str:
    """Formata no padrão pt-BR: 1.234,5."""
    fmt = f"{{:{'+' if sinal else ''},.{casas}f}}"
    return fmt.format(valor).replace(",", "\0").replace(".", ",").replace("\0", ".")
