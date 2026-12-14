"""Persistência em JSON na pasta `dados/` ao lado do projeto.

- perfil.json    : últimos valores digitados (reabre o app já preenchido)
- historico.json : um registro por plano gerado (acompanha a evolução)
"""
from __future__ import annotations

import json
from pathlib import Path

PASTA_DADOS = Path(__file__).resolve().parent.parent / "dados"
CAMINHO_PADRAO = PASTA_DADOS / "perfil.json"
CAMINHO_HISTORICO = PASTA_DADOS / "historico.json"
LIMITE_HISTORICO = 500


def _ler(caminho: Path, tipo: type):
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        return dados if isinstance(dados, tipo) else tipo()
    except (OSError, ValueError):
        return tipo()


def _gravar(dados, caminho: Path) -> bool:
    try:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        return True
    except OSError:
        return False


def carregar(caminho: Path = CAMINHO_PADRAO) -> dict:
    return _ler(caminho, dict)


def salvar(dados: dict, caminho: Path = CAMINHO_PADRAO) -> bool:
    """Retorna False se não conseguiu gravar (a interface avisa o usuário)."""
    return _gravar(dados, caminho)


def carregar_historico(caminho: Path = CAMINHO_HISTORICO) -> list[dict]:
    return _ler(caminho, list)


def registrar_historico(entrada: dict, caminho: Path = CAMINHO_HISTORICO) -> bool:
    historico = carregar_historico(caminho)
    historico.append(entrada)
    return _gravar(historico[-LIMITE_HISTORICO:], caminho)
