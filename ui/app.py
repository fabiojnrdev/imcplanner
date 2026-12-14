"""Janela principal: assistente em 4 etapas (Dados → Diagnóstico → Objetivo → Plano)."""
from __future__ import annotations

import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, ttk

from core import storage
from core.imc import classificar, faixa_saudavel_kg
from core.metabolismo import NivelAtividade, Sexo
from core.plano import (AVISO_LEGAL, ErroPlano, Objetivo, Perfil, gerar_plano,
                        objetivo_recomendado, peso_alvo_sugerido, restricoes,
                        validar_perfil, IDADE_ADULTO)
from core.relatorio import formatar_texto
from core.validacao import formatar, parse_altura, parse_inteiro, parse_numero
from . import tema
from .widgets import BarraIMC, GraficoProjecao, RotuloQuebra

ETAPAS = ("Dados", "Diagnóstico", "Objetivo", "Plano")
TEXTO_AVANCAR = ("Avançar", "Definir objetivo", "Gerar plano", "Novo cálculo")
DESCRICAO_OBJETIVO = {
    Objetivo.PERDER: "Calculamos um déficit calórico seguro até o peso-alvo.",
    Objetivo.MANTER: "Calculamos as calorias para manter o seu peso atual.",
    Objetivo.GANHAR: "Calculamos um superávit calórico moderado até o peso-alvo.",
}


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Planejador de IMC")
        self.geometry("700x780")
        self.minsize(620, 720)
        tema.aplicar(self)

        self.perfil: Perfil | None = None
        self.plano = None
        self.etapa = 0
        self._menor = False
        self._salvo: dict = storage.carregar()
        self._sexos = {s.value: s for s in Sexo}
        self._atividades = {n.rotulo: n for n in NivelAtividade}

        self.var_peso, self.var_altura, self.var_idade = (tk.StringVar() for _ in range(3))
        self.var_sexo, self.var_atividade = tk.StringVar(), tk.StringVar()
        self.var_objetivo = tk.StringVar()
        self.var_alvo, self.var_prazo = tk.StringVar(), tk.StringVar()

        self._montar_estrutura()
        self._montar_dados()
        self._montar_diagnostico()
        self._montar_objetivo()
        self._montar_plano()
        self._carregar_valores()
        self._ir_para(0)
        self.bind("<Return>", self._ao_enter)

    # ------------------------------------------------------------ estrutura
    def _montar_estrutura(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        topo = ttk.Frame(self, padding=(24, 18, 24, 6))
        topo.grid(row=0, column=0, sticky="ew")
        ttk.Label(topo, text="Planejador de IMC", style="Titulo.TLabel").grid(
            row=0, column=0, columnspan=len(ETAPAS), sticky="w")
        self.lbl_etapas = []
        for i, nome in enumerate(ETAPAS):
            lbl = ttk.Label(topo, text=f"{i + 1}. {nome}", style="Etapa.TLabel")
            lbl.grid(row=1, column=i, sticky="w", pady=(10, 0))
            topo.columnconfigure(i, weight=1)
            self.lbl_etapas.append(lbl)

        corpo = ttk.Frame(self, padding=(24, 10))
        corpo.grid(row=1, column=0, sticky="nsew")
        corpo.columnconfigure(0, weight=1)
        corpo.rowconfigure(0, weight=1)
        self.paginas = [ttk.Frame(corpo) for _ in ETAPAS]
        for p in self.paginas:
            p.grid(row=0, column=0, sticky="nsew")
            p.columnconfigure(0, weight=1)

        rodape = ttk.Frame(self, padding=(24, 6, 24, 18))
        rodape.grid(row=2, column=0, sticky="ew")
        rodape.columnconfigure(1, weight=1)
        self.lbl_msg = RotuloQuebra(rodape, style="Erro.TLabel")
        self.lbl_msg.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 8))
        self.btn_voltar = ttk.Button(rodape, text="Voltar", command=self._voltar)
        self.btn_voltar.grid(row=1, column=0)
        self.btn_extra = ttk.Button(rodape, text="Exportar (.txt)", command=self._exportar)
        self.btn_extra.grid(row=1, column=2, padx=8)
        self.btn_avancar = ttk.Button(rodape, text="Avançar", style="Accent.TButton",
                                      command=self._avancar)
        self.btn_avancar.grid(row=1, column=3)

    def _msg(self, texto: str = "", erro: bool = True) -> None:
        self.lbl_msg.configure(text=texto, style="Erro.TLabel" if erro else "Ok.TLabel")

    # ------------------------------------------------------------ etapa 1
    def _montar_dados(self) -> None:
        p = self.paginas[0]
        ttk.Label(p, text="Seus dados", style="Subtitulo.TLabel").grid(row=0, column=0, sticky="w")
        RotuloQuebra(p, text="Usamos estas informações para calcular o IMC e estimar "
                     "seu gasto calórico.", style="Sec.TLabel").grid(
            row=1, column=0, sticky="ew", pady=(2, 12))
        card = ttk.Frame(p, style="Card.TFrame", padding=20)
        card.grid(row=2, column=0, sticky="ew")
        card.columnconfigure(1, weight=1)

        entradas = (("Peso (kg)", self.var_peso), ("Altura (m ou cm)", self.var_altura),
                    ("Idade (anos)", self.var_idade))
        for i, (rotulo, var) in enumerate(entradas):
            ttk.Label(card, text=rotulo, style="Card.TLabel").grid(
                row=i, column=0, sticky="w", pady=7, padx=(0, 16))
            e = ttk.Entry(card, textvariable=var)
            e.grid(row=i, column=1, sticky="ew", pady=7)
            if i == 0:
                self.ent_peso = e
        combos = (("Sexo", self.var_sexo, list(self._sexos)),
                  ("Nível de atividade", self.var_atividade, list(self._atividades)))
        for j, (rotulo, var, valores) in enumerate(combos, start=len(entradas)):
            ttk.Label(card, text=rotulo, style="Card.TLabel").grid(
                row=j, column=0, sticky="w", pady=7, padx=(0, 16))
            cb = ttk.Combobox(card, textvariable=var, values=valores, state="readonly")
            cb.grid(row=j, column=1, sticky="ew", pady=7)
            cb.bind("<<ComboboxSelected>>", lambda e: e.widget.selection_clear())
        RotuloQuebra(p, text="Dica: a vírgula ou o ponto funcionam; altura em centímetros "
                     "(ex.: 175) também é aceita.", style="Sec.TLabel").grid(
            row=3, column=0, sticky="ew", pady=(10, 0))

    def _concluir_dados(self) -> None:
        try:
            perfil = Perfil(
                peso=parse_numero(self.var_peso.get(), "o peso"),
                altura=parse_altura(self.var_altura.get()),
                idade=parse_inteiro(self.var_idade.get(), "a idade"),
                sexo=self._sexos[self.var_sexo.get()],
                atividade=self._atividades[self.var_atividade.get()],
            )
            validar_perfil(perfil)
        except ValueError as e:
            self._msg(str(e))
            return
        self.perfil = perfil
        self.var_altura.set(formatar(perfil.altura, 2))
        salvou = self._salvar_estado()
        self._mostrar_diagnostico()
        self._ir_para(1)
        if not salvou:
            self._aviso_falha_salvar()

    # ------------------------------------------------------------ etapa 2
    def _montar_diagnostico(self) -> None:
        p = self.paginas[1]
        ttk.Label(p, text="Diagnóstico", style="Subtitulo.TLabel").grid(row=0, column=0, sticky="w")
        self.lbl_imc = ttk.Label(p, text="", style="Grande.TLabel")
        self.lbl_imc.grid(row=1, column=0, sticky="w", pady=(10, 0))
        self.lbl_cat = ttk.Label(p, text="", style="Categoria.TLabel")
        self.lbl_cat.grid(row=2, column=0, sticky="w")
        self.barra = BarraIMC(p)
        self.barra.grid(row=3, column=0, sticky="ew", pady=(14, 8))
        self.lbl_faixa = RotuloQuebra(p, text="")
        self.lbl_faixa.grid(row=4, column=0, sticky="ew", pady=(4, 0))
        self.lbl_dif = RotuloQuebra(p, text="")
        self.lbl_dif.grid(row=5, column=0, sticky="ew", pady=(4, 12))
        self.lbl_notas = RotuloQuebra(p, text="", style="Sec.TLabel")
        self.lbl_notas.grid(row=6, column=0, sticky="ew")

    def _mostrar_diagnostico(self) -> None:
        pf = self.perfil
        imc = pf.imc
        faixa = classificar(imc)
        lo, hi = faixa_saudavel_kg(pf.altura)
        self.lbl_imc.configure(text=formatar(imc, 1))
        self.lbl_cat.configure(text=faixa.nome, foreground=faixa.cor)
        self.barra.definir(imc)
        self.lbl_faixa.configure(text=f"Para {formatar(pf.altura, 2)} m, a faixa de peso normal "
                                 f"vai de {formatar(lo)} a {formatar(hi)} kg.")
        if pf.peso > hi:
            dif = f"Você está {formatar(pf.peso - hi)} kg acima do limite superior da faixa normal."
        elif pf.peso < lo:
            dif = f"Você está {formatar(lo - pf.peso)} kg abaixo do limite inferior da faixa normal."
        else:
            dif = "Você está dentro da faixa de peso normal."
        self.lbl_dif.configure(text=dif)
        notas = ["O IMC não distingue massa muscular de gordura e ignora idade e sexo. "
                 "Use-o como ponto de partida, não como diagnóstico."]
        self._menor = pf.idade < IDADE_ADULTO
        if self._menor:
            notas.insert(0, "ATENÇÃO: para menores de 19 anos o IMC adulto não se aplica "
                         "(usa-se percentil por idade e sexo). Não é possível gerar plano; "
                         "procure um pediatra ou nutricionista.")
        self.lbl_notas.configure(text="\n\n".join(notas))

    # ------------------------------------------------------------ etapa 3
    def _montar_objetivo(self) -> None:
        p = self.paginas[2]
        ttk.Label(p, text="Seu objetivo", style="Subtitulo.TLabel").grid(row=0, column=0, sticky="w")
        self.lbl_sugestao = RotuloQuebra(p, text="", style="Sec.TLabel")
        self.lbl_sugestao.grid(row=1, column=0, sticky="ew", pady=(2, 10))
        self.radios = {}
        for i, obj in enumerate(Objetivo):
            r = ttk.Radiobutton(p, text=obj.value, value=obj.name, variable=self.var_objetivo,
                                command=self._ao_mudar_objetivo)
            r.grid(row=2 + i, column=0, sticky="w")
            self.radios[obj] = r
        self.lbl_restricao = RotuloQuebra(p, text="", style="Erro.TLabel")
        self.lbl_restricao.grid(row=5, column=0, sticky="ew", pady=(6, 0))
        self.lbl_desc = RotuloQuebra(p, text="", style="Sec.TLabel")
        self.lbl_desc.grid(row=6, column=0, sticky="ew", pady=(10, 8))

        card = ttk.Frame(p, style="Card.TFrame", padding=20)
        card.grid(row=7, column=0, sticky="ew")
        card.columnconfigure(1, weight=1)
        ttk.Label(card, text="Peso-alvo (kg)", style="Card.TLabel").grid(
            row=0, column=0, sticky="w", pady=7, padx=(0, 16))
        self.ent_alvo = ttk.Entry(card, textvariable=self.var_alvo)
        self.ent_alvo.grid(row=0, column=1, sticky="ew", pady=7)
        ttk.Label(card, text="Prazo (semanas)", style="Card.TLabel").grid(
            row=1, column=0, sticky="w", pady=7, padx=(0, 16))
        self.ent_prazo = ttk.Entry(card, textvariable=self.var_prazo)
        self.ent_prazo.grid(row=1, column=1, sticky="ew", pady=7)
        RotuloQuebra(card, text="Prazo é opcional: em branco, usamos o ritmo recomendado.",
                     style="CardSec.TLabel", margem=40).grid(
            row=2, column=0, columnspan=2, sticky="ew")

    def _preparar_objetivo(self) -> None:
        pf = self.perfil
        restr = restricoes(pf)
        for obj, r in self.radios.items():
            r.state(["disabled"] if restr[obj] else ["!disabled"])
        motivos = list(dict.fromkeys(m for m in restr.values() if m))
        self.lbl_restricao.configure(text="\n".join(motivos))
        rec = objetivo_recomendado(pf)
        self.lbl_sugestao.configure(
            text=f"Com IMC {formatar(pf.imc)} ({classificar(pf.imc).nome}), "
                 f"sugerimos: {rec.value.lower()}.")
        escolhido = rec
        salvo = self._salvo.get("objetivo")
        if salvo in Objetivo.__members__ and not restr[Objetivo[salvo]]:
            escolhido = Objetivo[salvo]
        self.var_objetivo.set(escolhido.name)
        self._ao_mudar_objetivo(usar_salvo=escolhido.name == salvo)

    def _ao_mudar_objetivo(self, usar_salvo: bool = False) -> None:
        obj = Objetivo[self.var_objetivo.get()]
        self.lbl_desc.configure(text=DESCRICAO_OBJETIVO[obj])
        if obj is Objetivo.MANTER:
            self.var_alvo.set("")
            self.var_prazo.set("")
            self.ent_alvo.state(["disabled"])
            self.ent_prazo.state(["disabled"])
            return
        self.ent_alvo.state(["!disabled"])
        self.ent_prazo.state(["!disabled"])
        if usar_salvo and self._salvo.get("alvo"):
            self.var_alvo.set(self._salvo["alvo"])
            self.var_prazo.set(self._salvo.get("prazo", ""))
        else:
            self.var_alvo.set(formatar(peso_alvo_sugerido(self.perfil, obj), 1))
            self.var_prazo.set("")

    def _concluir_objetivo(self) -> None:
        try:
            obj = Objetivo[self.var_objetivo.get()]
            alvo = prazo = None
            if obj is not Objetivo.MANTER:
                alvo = parse_numero(self.var_alvo.get(), "o peso-alvo")
                if self.var_prazo.get().strip():
                    prazo = parse_inteiro(self.var_prazo.get(), "o prazo (em semanas)")
            plano = gerar_plano(self.perfil, obj, alvo, prazo)
        except (ErroPlano, ValueError, KeyError) as e:
            self._msg(str(e))
            return
        self.plano = plano
        salvou = self._salvar_estado()
        pf = plano.perfil
        salvou = storage.registrar_historico({
            "data": datetime.now().isoformat(timespec="minutes"),
            "peso": pf.peso, "altura": pf.altura, "imc": round(pf.imc, 1),
            "categoria": classificar(pf.imc).nome, "objetivo": plano.objetivo.value,
            "peso_alvo": plano.peso_alvo, "semanas": plano.semanas,
            "calorias": plano.calorias}) and salvou
        self._preencher_plano(plano)
        self._ir_para(3)
        if not salvou:
            self._aviso_falha_salvar()

    # ------------------------------------------------------------ etapa 4
    def _montar_plano(self) -> None:
        p = self.paginas[3]
        p.rowconfigure(0, weight=1)
        self.nb = ttk.Notebook(p)
        self.nb.grid(row=0, column=0, sticky="nsew")
        self.aba_resumo = ttk.Frame(self.nb, padding=16)
        self.aba_cron = ttk.Frame(self.nb, padding=12)
        self.aba_proj = ttk.Frame(self.nb, padding=12)
        self.aba_avisos = ttk.Frame(self.nb, padding=16)
        self.aba_hist = ttk.Frame(self.nb, padding=12)
        for aba, nome in ((self.aba_resumo, "Resumo"), (self.aba_cron, "Cronograma"),
                          (self.aba_proj, "Projeção"), (self.aba_hist, "Histórico"),
                          (self.aba_avisos, "Avisos")):
            aba.columnconfigure(0, weight=1)
            self.nb.add(aba, text=nome)

        self.aba_cron.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(self.aba_cron, columns=("dia", "atividade", "detalhe"),
                                 show="headings", selectmode="none")
        for col, titulo, larg, estica in (("dia", "Dia", 90, False),
                                          ("atividade", "Atividade", 280, True),
                                          ("detalhe", "Duração", 130, False)):
            self.tree.heading(col, text=titulo, anchor="w")
            self.tree.column(col, width=larg, stretch=estica, anchor="w")
        self.tree.grid(row=0, column=0, sticky="nsew")

        self.aba_hist.rowconfigure(0, weight=1)
        cols = (("data", "Data", 130), ("peso", "Peso", 70), ("imc", "IMC", 55),
                ("objetivo", "Objetivo", 100), ("calorias", "Meta kcal", 80))
        self.tree_hist = ttk.Treeview(self.aba_hist, columns=[c[0] for c in cols],
                                      show="headings", selectmode="none")
        for col, titulo, larg in cols:
            self.tree_hist.heading(col, text=titulo, anchor="w")
            self.tree_hist.column(col, width=larg, stretch=col == "objetivo", anchor="w")
        self.tree_hist.grid(row=0, column=0, sticky="nsew")
        RotuloQuebra(self.aba_hist, text="Cada plano gerado fica registrado na pasta dados/ "
                     "para você acompanhar sua evolução.", style="Sec.TLabel").grid(
            row=1, column=0, sticky="ew", pady=(8, 0))

        self.aba_proj.rowconfigure(0, weight=1)
        self.grafico = GraficoProjecao(self.aba_proj)
        self.grafico.grid(row=0, column=0, sticky="nsew")
        RotuloQuebra(self.aba_proj, text="Projeção linear do peso. O progresso real varia; "
                     "reavalie a cada 2–4 semanas.", style="Sec.TLabel").grid(
            row=1, column=0, sticky="ew", pady=(8, 0))

    def _secao(self, titulo: str, linhas: list[tuple[str, str]]) -> None:
        r = self.aba_resumo.grid_size()[1]
        ttk.Label(self.aba_resumo, text=titulo, style="Subtitulo.TLabel").grid(
            row=r, column=0, columnspan=2, sticky="w", pady=(0 if r == 0 else 14, 4))
        for i, (k, v) in enumerate(linhas, start=r + 1):
            ttk.Label(self.aba_resumo, text=k, style="Sec.TLabel").grid(
                row=i, column=0, sticky="w", pady=2, padx=(0, 20))
            ttk.Label(self.aba_resumo, text=v).grid(row=i, column=1, sticky="w", pady=2)

    def _preencher_plano(self, pl) -> None:
        pf = pl.perfil
        for w in self.aba_resumo.winfo_children():
            w.destroy()
        for w in self.aba_avisos.winfo_children():
            w.destroy()
        self.tree.delete(*self.tree.get_children())

        manter = pl.objetivo is Objetivo.MANTER
        meta = [("Objetivo", pl.objetivo.value),
                ("Peso", f"{formatar(pf.peso)} kg" if manter
                 else f"{formatar(pf.peso)} kg  →  {formatar(pl.peso_alvo)} kg"),
                ("IMC", f"{formatar(pf.imc)}  →  {formatar(pl.imc_alvo)}  ({classificar(pl.imc_alvo).nome})"
                 if not manter else f"{formatar(pf.imc)} ({classificar(pf.imc).nome})")]
        if manter:
            meta += [("Prazo", "Contínuo (reavalie a cada 4 semanas)")]
        else:
            meta += [("Prazo", f"{pl.semanas} semanas (até {pl.data_final:%d/%m/%Y})"),
                     ("Ritmo", f"{formatar(pl.ritmo_semanal, 2, sinal=True)} kg/semana")]
        diff = pl.calorias - round(pl.gasto)
        m = pl.macros
        self._secao("Meta", meta)
        self._secao("Calorias", [
            ("Metabolismo basal", f"{formatar(pl.tmb, 0)} kcal/dia"),
            ("Gasto total estimado", f"{formatar(pl.gasto, 0)} kcal/dia"),
            ("Meta diária", f"{formatar(pl.calorias, 0)} kcal  ({formatar(diff, 0, sinal=True)})")])
        self._secao("Macronutrientes (por dia)", [
            ("Proteínas", f"{m.proteina_g} g"), ("Carboidratos", f"{m.carbo_g} g"),
            ("Gorduras", f"{m.gordura_g} g")])

        self.tree_hist.delete(*self.tree_hist.get_children())
        for e in reversed(storage.carregar_historico()):
            try:
                quando = datetime.fromisoformat(e["data"]).strftime("%d/%m/%Y %H:%M")
                self.tree_hist.insert("", "end", values=(
                    quando, f"{formatar(e['peso'])} kg", formatar(e["imc"]),
                    e["objetivo"], formatar(e["calorias"], 0)))
            except (KeyError, ValueError, TypeError):
                continue
        for linha in pl.cronograma:
            self.tree.insert("", "end", values=linha)
        self.grafico.definir(pl.projecao, faixa_saudavel_kg(pf.altura))

        for i, aviso in enumerate(pl.avisos):
            RotuloQuebra(self.aba_avisos, text=f"•  {aviso}", margem=32).grid(
                row=i, column=0, sticky="ew", pady=4)
        RotuloQuebra(self.aba_avisos, text=AVISO_LEGAL, style="Sec.TLabel", margem=32).grid(
            row=len(pl.avisos), column=0, sticky="ew", pady=(16, 0))
        self.nb.select(0)

    def _exportar(self) -> None:
        if not self.plano:
            return
        caminho = filedialog.asksaveasfilename(
            parent=self, defaultextension=".txt", initialfile="plano_imc.txt",
            filetypes=[("Texto", "*.txt")])
        if not caminho:
            return
        try:
            Path(caminho).write_text(formatar_texto(self.plano), encoding="utf-8")
            self._msg(f"Plano salvo em {caminho}", erro=False)
        except OSError as e:
            self._msg(f"Não foi possível salvar: {e}")

    # ------------------------------------------------------------ navegação
    def _carregar_valores(self) -> None:
        s = self._salvo
        self.var_peso.set(s.get("peso", ""))
        self.var_altura.set(s.get("altura", ""))
        self.var_idade.set(s.get("idade", ""))
        sexo = s.get("sexo")
        self.var_sexo.set(Sexo[sexo].value if sexo in Sexo.__members__ else Sexo.MASCULINO.value)
        ativ = s.get("atividade")
        self.var_atividade.set(NivelAtividade[ativ].rotulo if ativ in NivelAtividade.__members__
                               else NivelAtividade.LEVE.rotulo)

    def _aviso_falha_salvar(self) -> None:
        self._msg(f"Não foi possível gravar em {storage.PASTA_DADOS}. "
                  "Verifique as permissões da pasta; o app segue funcionando.")

    def _salvar_estado(self) -> bool:
        self._salvo.update(
            peso=self.var_peso.get(), altura=self.var_altura.get(), idade=self.var_idade.get(),
            sexo=self._sexos[self.var_sexo.get()].name,
            atividade=self._atividades[self.var_atividade.get()].name)
        if self.etapa == 2:
            self._salvo.update(objetivo=self.var_objetivo.get(), alvo=self.var_alvo.get(),
                               prazo=self.var_prazo.get())
        return storage.salvar(self._salvo)

    def _ir_para(self, i: int) -> None:
        self.etapa = i
        for n, pagina in enumerate(self.paginas):
            pagina.grid() if n == i else pagina.grid_remove()
        for n, lbl in enumerate(self.lbl_etapas):
            lbl.configure(style="EtapaAtiva.TLabel" if n == i
                          else "EtapaOk.TLabel" if n < i else "Etapa.TLabel")
        self._msg("")
        (self.btn_voltar.grid if i > 0 else self.btn_voltar.grid_remove)()
        (self.btn_extra.grid if i == 3 else self.btn_extra.grid_remove)()
        self.btn_avancar.configure(text=TEXTO_AVANCAR[i])
        self.btn_avancar.state(["disabled"] if (i == 1 and self._menor) else ["!disabled"])
        if i == 0:
            self.ent_peso.focus_set()
        elif i == 2:
            self.ent_alvo.focus_set()

    def _avancar(self) -> None:
        self._msg("")
        if self.etapa == 0:
            self._concluir_dados()
        elif self.etapa == 1:
            self._preparar_objetivo()
            self._ir_para(2)
        elif self.etapa == 2:
            self._concluir_objetivo()
        else:
            self._ir_para(0)

    def _voltar(self) -> None:
        if self.etapa > 0:
            self._ir_para(self.etapa - 1)

    def _ao_enter(self, _evento) -> None:
        if self.etapa < 3 and not self.btn_avancar.instate(["disabled"]):
            self._avancar()
