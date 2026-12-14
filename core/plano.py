"""Geração do plano: objetivo, prazo, calorias, macros, projeção e cronograma."""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum

from .imc import calcular_imc, classificar, faixa_saudavel_kg, peso_para_imc, PESO_MAX, PESO_MIN
from .metabolismo import NivelAtividade, Sexo, gasto_total, tmb_mifflin
from .validacao import formatar

KCAL_POR_KG = 7700.0
IDADE_MIN, IDADE_MAX, IDADE_ADULTO = 5, 110, 19
LIMITE_SEMANAS = 104
PISO_KCAL = {Sexo.MASCULINO: 1500, Sexo.FEMININO: 1200}

AVISO_LEGAL = (
    "Este plano é uma estimativa educativa baseada em fórmulas populacionais. "
    "Não substitui avaliação de nutricionista ou médico, principalmente se você "
    "tem alguma condição de saúde, usa medicamentos, está grávida ou amamentando."
)


class Objetivo(Enum):
    PERDER = "Perder peso"
    MANTER = "Manter peso"
    GANHAR = "Ganhar peso"


class ErroPlano(ValueError):
    """Objetivo/meta/prazo que o app se recusa a planejar por segurança."""


@dataclass(frozen=True)
class Perfil:
    peso: float
    altura: float
    idade: int
    sexo: Sexo
    atividade: NivelAtividade

    @property
    def imc(self) -> float:
        return calcular_imc(self.peso, self.altura)


@dataclass(frozen=True)
class Macros:
    proteina_g: int
    carbo_g: int
    gordura_g: int


@dataclass(frozen=True)
class Plano:
    perfil: Perfil
    objetivo: Objetivo
    peso_alvo: float
    imc_alvo: float
    semanas: int
    ritmo_semanal: float          # kg/semana, com sinal
    data_final: date | None
    tmb: float
    gasto: float
    calorias: int
    macros: Macros
    projecao: list[tuple[int, float]]
    cronograma: list[tuple[str, str, str]]
    avisos: list[str]


def validar_perfil(p: Perfil) -> None:
    calcular_imc(p.peso, p.altura)
    if not IDADE_MIN <= p.idade <= IDADE_MAX:
        raise ValueError(f"Idade fora do intervalo aceito ({IDADE_MIN}–{IDADE_MAX} anos).")


def restricoes(perfil: Perfil) -> dict[Objetivo, str | None]:
    """Motivo pelo qual cada objetivo está bloqueado (None = liberado)."""
    if perfil.idade < IDADE_ADULTO:
        msg = (
            "Para menores de 19 anos o IMC adulto não se aplica (usa-se percentil por "
            "idade e sexo). Não geramos plano; procure um pediatra ou nutricionista."
        )
        return {o: msg for o in Objetivo}
    imc = perfil.imc
    return {
        Objetivo.PERDER: (
            "Perder peso está indisponível: seu IMC está abaixo de 18,5."
            if imc < 18.5 else None
        ),
        Objetivo.MANTER: None,
        Objetivo.GANHAR: (
            "Ganhar peso está indisponível: seu IMC já é 25 ou mais. Se a meta é massa "
            "muscular, procure um profissional que avalie sua composição corporal."
            if imc >= 25 else None
        ),
    }


def objetivo_recomendado(perfil: Perfil) -> Objetivo:
    imc = perfil.imc
    if imc < 18.5:
        return Objetivo.GANHAR
    return Objetivo.MANTER if imc < 25 else Objetivo.PERDER


def peso_alvo_sugerido(perfil: Perfil, objetivo: Objetivo) -> float:
    h, peso, imc = perfil.altura, perfil.peso, perfil.imc
    lo, hi = faixa_saudavel_kg(h)
    if objetivo is Objetivo.MANTER:
        return round(peso, 1)
    if objetivo is Objetivo.PERDER:
        alvo = peso_para_imc(24.0, h) if imc >= 25 else max(peso - 2.0, lo)
        return round(min(alvo, peso - 0.1), 1)
    if imc < 18.5:
        return round(peso_para_imc(21.0, h), 1)
    return round(min(peso + 2.0, hi), 1)


def calcular_macros(calorias: int, peso_ref: float, objetivo: Objetivo) -> Macros:
    g_por_kg = {Objetivo.PERDER: 1.8, Objetivo.MANTER: 1.4, Objetivo.GANHAR: 1.8}[objetivo]
    kcal_prot = min(g_por_kg * peso_ref * 4, calorias * 0.35)
    kcal_gord = calorias * 0.25
    kcal_carb = max(0.0, calorias - kcal_prot - kcal_gord)
    return Macros(round(kcal_prot / 4), round(kcal_carb / 4), round(kcal_gord / 9))


_CRONOGRAMAS = {
    Objetivo.PERDER: [
        ("Segunda", "Treino de força — corpo inteiro", "45–60 min"),
        ("Terça", "Cardio moderado", "30–45 min"),
        ("Quarta", "Treino de força — corpo inteiro", "45–60 min"),
        ("Quinta", "Caminhada leve (descanso ativo)", "30 min"),
        ("Sexta", "Treino de força — corpo inteiro", "45–60 min"),
        ("Sábado", "Cardio moderado ou atividade prazerosa", "45–60 min"),
        ("Domingo", "Descanso", "Sono e recuperação"),
    ],
    Objetivo.MANTER: [
        ("Segunda", "Treino de força", "40–60 min"),
        ("Terça", "Cardio moderado", "30–40 min"),
        ("Quarta", "Descanso ativo (caminhada, alongamento)", "20–30 min"),
        ("Quinta", "Treino de força", "40–60 min"),
        ("Sexta", "Cardio moderado", "30–40 min"),
        ("Sábado", "Atividade livre (esporte, bicicleta…)", "45–60 min"),
        ("Domingo", "Descanso", "Sono e recuperação"),
    ],
    Objetivo.GANHAR: [
        ("Segunda", "Força — superiores (empurrar)", "50–70 min"),
        ("Terça", "Força — inferiores", "50–70 min"),
        ("Quarta", "Descanso ou caminhada leve", "20–30 min"),
        ("Quinta", "Força — superiores (puxar)", "50–70 min"),
        ("Sexta", "Força — inferiores e abdômen", "50–70 min"),
        ("Sábado", "Cardio leve", "20–30 min"),
        ("Domingo", "Descanso", "Dormir 7–9 h"),
    ],
}


def gerar_plano(
    perfil: Perfil,
    objetivo: Objetivo,
    peso_alvo: float | None = None,
    semanas: int | None = None,
    hoje: date | None = None,
) -> Plano:
    validar_perfil(perfil)
    motivo = restricoes(perfil)[objetivo]
    if motivo:
        raise ErroPlano(motivo)

    hoje = hoje or date.today()
    peso, h = perfil.peso, perfil.altura
    lo, hi = faixa_saudavel_kg(h)
    tmb = tmb_mifflin(peso, h, perfil.idade, perfil.sexo)
    gasto = gasto_total(tmb, perfil.atividade)
    piso = PISO_KCAL[perfil.sexo]
    avisos: list[str] = []

    if objetivo is Objetivo.MANTER:
        alvo, semanas_n, ritmo = peso, 0, 0.0
        calorias = round(gasto)
    else:
        if peso_alvo is None:
            raise ErroPlano("Informe o peso-alvo.")
        if not PESO_MIN <= peso_alvo <= PESO_MAX:
            raise ErroPlano("Peso-alvo fora do intervalo aceito.")
        alvo = peso_alvo
        delta = alvo - peso
        if objetivo is Objetivo.PERDER and delta >= 0:
            raise ErroPlano("Para perder peso, o peso-alvo deve ser menor que o atual.")
        if objetivo is Objetivo.GANHAR and delta <= 0:
            raise ErroPlano("Para ganhar peso, o peso-alvo deve ser maior que o atual.")
        imc_alvo = calcular_imc(alvo, h)
        if imc_alvo < 18.5:
            raise ErroPlano(
                f"Esse peso-alvo daria IMC {formatar(imc_alvo)} (abaixo do peso). "
                f"O mínimo seguro para a sua altura é {formatar(lo)} kg."
            )
        if objetivo is Objetivo.GANHAR and imc_alvo >= 25:
            raise ErroPlano(
                f"Esse peso-alvo daria IMC {formatar(imc_alvo)} (acima da faixa normal). "
                f"O máximo para a sua altura é {formatar(hi)} kg."
            )

        total = abs(delta)
        if objetivo is Objetivo.PERDER:
            folga = gasto - piso
            if folga <= 0:
                raise ErroPlano(
                    "Seu gasto estimado já está no piso calórico seguro; não há margem "
                    "para déficit. Procure um nutricionista."
                )
            ritmo_max = min(0.010 * peso, folga * 7 / KCAL_POR_KG)
            ritmo_rec = min(0.005 * peso, ritmo_max)
        else:
            ritmo_max, ritmo_rec = 0.005 * peso, 0.0025 * peso

        sem_min = max(1, math.ceil(total / ritmo_max - 1e-9))
        sem_rec = max(1, math.ceil(total / ritmo_rec - 1e-9))

        if semanas is None:
            semanas_n = min(sem_rec, max(sem_min, LIMITE_SEMANAS)) if sem_min <= LIMITE_SEMANAS else sem_min
        else:
            if semanas < 1:
                raise ErroPlano("O prazo deve ser de pelo menos 1 semana.")
            semanas_n = semanas
            if semanas_n < sem_min:
                raise ErroPlano(
                    f"Prazo curto demais para um ritmo seguro. Para essa meta, o mínimo "
                    f"é {sem_min} semanas (≈ {formatar(sem_min / 4.345)} meses)."
                )
        if semanas_n > LIMITE_SEMANAS:
            raise ErroPlano(
                f"O prazo máximo é {LIMITE_SEMANAS} semanas (2 anos). Para metas maiores, "
                "defina uma meta intermediária e reavalie depois."
            )

        ritmo = delta / semanas_n
        calorias = round(gasto + ritmo * KCAL_POR_KG / 7)
        if objetivo is Objetivo.PERDER:
            calorias = max(calorias, piso)
        if semanas_n < sem_rec:
            avisos.append(
                "Seu prazo é mais agressivo que o ritmo recomendado. Ele é seguro, "
                "mas exige consistência; deixe o prazo em branco para o ritmo ideal."
            )
        if objetivo is Objetivo.PERDER and imc_alvo >= 25:
            avisos.append("O peso-alvo ainda está em sobrepeso. Reavalie a meta ao atingi-lo.")

    imc_alvo = calcular_imc(alvo, h)
    peso_ref = peso if perfil.imc < 30 else peso_para_imc(25.0, h)
    macros = calcular_macros(calorias, peso_ref, objetivo)

    if semanas_n:
        projecao = [(s, peso + (alvo - peso) * s / semanas_n) for s in range(semanas_n + 1)]
        data_final = hoje + timedelta(weeks=semanas_n)
    else:
        projecao = [(s, peso) for s in range(13)]
        data_final = None

    if perfil.imc < 25 and objetivo is Objetivo.PERDER:
        avisos.append("Você já está na faixa normal; a perda será pequena e gradual.")
    if perfil.idade >= 65:
        avisos.append("Acima de 65 anos, faixas de peso um pouco mais altas costumam ser "
                      "adequadas. Combine a meta com seu médico.")
    if perfil.atividade is NivelAtividade.SEDENTARIO:
        avisos.append("Como você é sedentário, comece o cronograma com metade do volume "
                      "nas duas primeiras semanas e aumente aos poucos.")
    avisos.append("O IMC não distingue massa muscular de gordura; se você treina há "
                  "anos, ele pode superestimar seu excesso de peso.")
    avisos.append("Reavalie peso e medidas a cada 2–4 semanas e ajuste as calorias se o "
                  "progresso real fugir do previsto.")

    return Plano(
        perfil=perfil, objetivo=objetivo, peso_alvo=alvo, imc_alvo=imc_alvo,
        semanas=semanas_n, ritmo_semanal=ritmo, data_final=data_final,
        tmb=tmb, gasto=gasto, calorias=calorias, macros=macros,
        projecao=projecao, cronograma=list(_CRONOGRAMAS[objetivo]), avisos=avisos,
    )
