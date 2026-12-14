"""Cálculo e classificação do IMC (faixas da OMS para adultos)."""
from __future__ import annotations

import math
from dataclasses import dataclass

PESO_MIN, PESO_MAX = 10.0, 400.0
ALTURA_MIN, ALTURA_MAX = 0.5, 2.5


@dataclass(frozen=True)
class Faixa:
    nome: str
    minimo: float
    maximo: float  # exclusivo
    cor: str


# Única fonte de verdade das faixas: barra, categoria e regras usam esta tabela.
FAIXAS: tuple[Faixa, ...] = (
    Faixa("Abaixo do peso", 0.0, 18.5, "#4FC3F7"),
    Faixa("Peso normal", 18.5, 25.0, "#66BB6A"),
    Faixa("Sobrepeso", 25.0, 30.0, "#FFD54F"),
    Faixa("Obesidade grau I", 30.0, 35.0, "#FFA726"),
    Faixa("Obesidade grau II", 35.0, 40.0, "#FF7043"),
    Faixa("Obesidade grau III", 40.0, math.inf, "#E53935"),
)


def calcular_imc(peso: float, altura: float) -> float:
    if not PESO_MIN <= peso <= PESO_MAX:
        raise ValueError(f"Peso fora do intervalo aceito ({PESO_MIN:g}–{PESO_MAX:g} kg).")
    if not ALTURA_MIN <= altura <= ALTURA_MAX:
        raise ValueError(f"Altura fora do intervalo aceito ({ALTURA_MIN:g}–{ALTURA_MAX:g} m).")
    return peso / altura**2


def classificar(imc: float) -> Faixa:
    for faixa in FAIXAS:
        if faixa.minimo <= imc < faixa.maximo:
            return faixa
    return FAIXAS[0]


def peso_para_imc(imc: float, altura: float) -> float:
    return imc * altura**2


def faixa_saudavel_kg(altura: float) -> tuple[float, float]:
    """Peso mínimo e máximo (kg, 1 casa) para IMC entre 18,5 e 24,9."""
    minimo = math.ceil(peso_para_imc(18.5, altura) * 10) / 10
    maximo = math.floor(peso_para_imc(24.9, altura) * 10) / 10
    return minimo, maximo
