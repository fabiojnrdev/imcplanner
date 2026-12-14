"""Metabolismo basal (Mifflin-St Jeor) e gasto energético total."""
from __future__ import annotations

from enum import Enum


class Sexo(Enum):
    MASCULINO = "Masculino"
    FEMININO = "Feminino"


class NivelAtividade(Enum):
    SEDENTARIO = ("Sedentário (pouco ou nenhum exercício)", 1.2)
    LEVE = ("Leve (exercício 1–3 dias por semana)", 1.375)
    MODERADO = ("Moderado (exercício 3–5 dias por semana)", 1.55)
    INTENSO = ("Intenso (exercício 6–7 dias por semana)", 1.725)
    MUITO_INTENSO = ("Muito intenso (treino pesado ou trabalho braçal)", 1.9)

    @property
    def rotulo(self) -> str:
        return self.value[0]

    @property
    def fator(self) -> float:
        return self.value[1]


def tmb_mifflin(peso: float, altura_m: float, idade: int, sexo: Sexo) -> float:
    base = 10 * peso + 6.25 * (altura_m * 100) - 5 * idade
    return base + (5 if sexo is Sexo.MASCULINO else -161)


def gasto_total(tmb: float, atividade: NivelAtividade) -> float:
    return tmb * atividade.fator
