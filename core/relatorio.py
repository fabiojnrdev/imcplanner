"""Exportação do plano em texto simples."""
from __future__ import annotations

from .imc import classificar
from .plano import AVISO_LEGAL, Objetivo, Plano
from .validacao import formatar


def formatar_texto(p: Plano) -> str:
    pf = p.perfil
    L = ["PLANO — CALCULADORA DE IMC", "=" * 40, ""]
    L += [f"Objetivo: {p.objetivo.value}",
          f"Peso atual: {formatar(pf.peso)} kg | Altura: {formatar(pf.altura, 2)} m | Idade: {pf.idade}",
          f"IMC atual: {formatar(pf.imc)} ({classificar(pf.imc).nome})"]
    if p.objetivo is not Objetivo.MANTER:
        L += [f"Peso-alvo: {formatar(p.peso_alvo)} kg (IMC {formatar(p.imc_alvo)})",
              f"Prazo: {p.semanas} semanas (até {p.data_final:%d/%m/%Y})",
              f"Ritmo: {formatar(p.ritmo_semanal, 2, sinal=True)} kg/semana"]
    L += ["", "CALORIAS",
          f"  Metabolismo basal: {formatar(p.tmb, 0)} kcal/dia",
          f"  Gasto total estimado: {formatar(p.gasto, 0)} kcal/dia",
          f"  Meta diária: {formatar(p.calorias, 0)} kcal",
          "", "MACRONUTRIENTES (por dia)",
          f"  Proteínas: {p.macros.proteina_g} g",
          f"  Carboidratos: {p.macros.carbo_g} g",
          f"  Gorduras: {p.macros.gordura_g} g",
          "", "CRONOGRAMA SEMANAL"]
    L += [f"  {d:<8} {a} ({det})" for d, a, det in p.cronograma]
    L += ["", "AVISOS"] + [f"  - {a}" for a in p.avisos] + ["", AVISO_LEGAL, ""]
    return "\n".join(L)
