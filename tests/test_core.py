from datetime import date

import pytest

from core import storage
from core.imc import calcular_imc, classificar, faixa_saudavel_kg
from core.metabolismo import NivelAtividade, Sexo, tmb_mifflin
from core.plano import ErroPlano, Objetivo, Perfil, gerar_plano, restricoes, peso_alvo_sugerido
from core.relatorio import formatar_texto
from core.validacao import formatar, parse_altura, parse_inteiro, parse_numero


def perfil(peso=85, altura=1.75, idade=30, sexo=Sexo.MASCULINO, ativ=NivelAtividade.LEVE):
    return Perfil(peso, altura, idade, sexo, ativ)


# ---------- parsing ----------
def test_virgula_decimal():
    assert parse_numero("70,5", "o peso") == 70.5
    assert parse_altura("1,75") == 1.75
    assert parse_altura("175") == 1.75  # centímetros


@pytest.mark.parametrize("txt", ["", "abc", "nan", "inf"])
def test_parse_invalido(txt):
    with pytest.raises(ValueError):
        parse_numero(txt, "o peso")


def test_idade_inteira():
    assert parse_inteiro("30", "a idade") == 30
    with pytest.raises(ValueError):
        parse_inteiro("30,5", "a idade")


def test_formatar_ptbr():
    assert formatar(1234.5) == "1.234,5"
    assert formatar(-0.44, 2, sinal=True) == "-0,44"


# ---------- IMC ----------
@pytest.mark.parametrize("imc,nome", [
    (18.49, "Abaixo do peso"), (18.5, "Peso normal"), (24.99, "Peso normal"),
    (25, "Sobrepeso"), (30, "Obesidade grau I"), (35, "Obesidade grau II"),
    (40, "Obesidade grau III"), (55, "Obesidade grau III"),
])
def test_classificacao_bordas(imc, nome):
    assert classificar(imc).nome == nome


def test_altura_zero_e_cm_rejeitados():
    with pytest.raises(ValueError):
        calcular_imc(70, 0)
    with pytest.raises(ValueError):
        calcular_imc(70, 175)
    with pytest.raises(ValueError):
        calcular_imc(-5, 1.7)


def test_faixa_saudavel():
    lo, hi = faixa_saudavel_kg(1.75)
    assert (lo, hi) == (56.7, 76.2)


def test_tmb_mifflin():
    assert tmb_mifflin(80, 1.80, 30, Sexo.MASCULINO) == pytest.approx(1780)
    assert tmb_mifflin(60, 1.65, 30, Sexo.FEMININO) == pytest.approx(1320.25)


# ---------- plano ----------
def test_perder_ritmo_automatico():
    p = gerar_plano(perfil(), Objetivo.PERDER, 74.0, hoje=date(2026, 1, 1))
    assert p.semanas > 0 and p.ritmo_semanal < 0
    assert abs(p.ritmo_semanal) <= 0.01 * 85
    assert p.calorias < p.gasto
    assert p.projecao[0][1] == 85 and p.projecao[-1][1] == pytest.approx(74.0)
    assert p.data_final == date(2026, 1, 1) + __import__("datetime").timedelta(weeks=p.semanas)
    assert "Perder" in formatar_texto(p)


def test_perder_bloqueado_abaixo_do_peso():
    with pytest.raises(ErroPlano):
        gerar_plano(perfil(peso=50), Objetivo.PERDER, 48)


def test_peso_alvo_que_leva_a_abaixo_do_peso():
    with pytest.raises(ErroPlano, match="abaixo do peso"):
        gerar_plano(perfil(), Objetivo.PERDER, 50)


def test_prazo_curto_demais():
    with pytest.raises(ErroPlano, match="mínimo"):
        gerar_plano(perfil(), Objetivo.PERDER, 74.0, semanas=2)


def test_piso_calorico_respeitado():
    p = perfil(peso=60, altura=1.60, idade=50, sexo=Sexo.FEMININO, ativ=NivelAtividade.SEDENTARIO)
    plano = gerar_plano(p, Objetivo.PERDER, 55.0)
    assert plano.calorias >= 1200


def test_menor_de_idade_sem_plano():
    for obj in Objetivo:
        with pytest.raises(ErroPlano):
            gerar_plano(perfil(idade=16), obj, 60)


def test_ganhar_e_limites():
    p = perfil(peso=52, altura=1.75)  # IMC 17
    plano = gerar_plano(p, Objetivo.GANHAR, 60.0)
    assert plano.calorias > plano.gasto and plano.ritmo_semanal > 0
    with pytest.raises(ErroPlano):
        gerar_plano(p, Objetivo.GANHAR, 80.0)          # IMC alvo >= 25
    with pytest.raises(ErroPlano):
        gerar_plano(perfil(peso=85), Objetivo.GANHAR, 90)  # já em sobrepeso


def test_manter():
    plano = gerar_plano(perfil(peso=70), Objetivo.MANTER)
    assert plano.calorias == round(plano.gasto) and plano.semanas == 0


def test_meta_enorme_exige_meta_intermediaria():
    p = perfil(peso=200, altura=1.75)
    with pytest.raises(ErroPlano, match="intermediária"):
        gerar_plano(p, Objetivo.PERDER, 70, semanas=150)
    assert gerar_plano(p, Objetivo.PERDER, 70).semanas == 104  # automático respeita o teto


def test_macros_fecham_calorias():
    m = gerar_plano(perfil(), Objetivo.PERDER, 74.0).macros
    plano = gerar_plano(perfil(), Objetivo.PERDER, 74.0)
    kcal = m.proteina_g * 4 + m.carbo_g * 4 + m.gordura_g * 9
    assert kcal == pytest.approx(plano.calorias, abs=15)


def test_restricoes_e_sugestao():
    r = restricoes(perfil(peso=50))
    assert r[Objetivo.PERDER] and r[Objetivo.GANHAR] is None
    for obj in Objetivo:
        p = perfil(peso=85)
        if restricoes(p)[obj] is None and obj is not Objetivo.MANTER:
            gerar_plano(p, obj, peso_alvo_sugerido(p, obj))


# ---------- storage ----------
def test_storage_roundtrip(tmp_path):
    c = tmp_path / "x" / "perfil.json"
    assert storage.carregar(c) == {}
    storage.salvar({"peso": "70,5"}, c)
    assert storage.carregar(c) == {"peso": "70,5"}


def test_historico(tmp_path):
    c = tmp_path / "h.json"
    assert storage.carregar_historico(c) == []
    for i in range(3):
        assert storage.registrar_historico({"n": i}, c)
    assert [e["n"] for e in storage.carregar_historico(c)] == [0, 1, 2]


def test_salvar_falha_retorna_false(tmp_path):
    bloqueio = tmp_path / "arquivo"
    bloqueio.write_text("x")
    assert storage.salvar({"a": 1}, bloqueio / "sub" / "p.json") is False
