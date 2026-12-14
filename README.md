# Planejador de IMC

Aplicativo desktop (Python + tkinter/ttk, sem dependências externas) que vai além do cálculo de IMC: a partir dos dados da pessoa e do objetivo escolhido (perder, manter ou ganhar peso), gera um **plano completo** com meta, prazo, calorias, macronutrientes, cronograma semanal e projeção.

> Projeto de TCC do curso técnico em Desenvolvimento de Sistemas, reconstruído do zero.

## Como executar

Requisitos: **Python 3.10+** com tkinter (já vem no instalador oficial do Python para Windows e macOS; no Linux: `sudo apt install python3-tk`).

```
python main.py
```

Testes do núcleo (opcional, requer `pytest`):

```
pip install pytest
python -m pytest
```

## Funcionalidades

O app é um assistente de 4 etapas, com indicador de progresso no topo:

### 1. Dados
- Peso (kg), altura, idade, sexo e nível de atividade física.
- Aceita **vírgula ou ponto** como separador decimal (`1,75` ou `1.75`).
- Aceita altura em **centímetros** (`175` é convertido para `1,75 m`).
- Validação com mensagens claras (campo vazio, texto, valores fora de faixa). Limites aceitos: peso 10–400 kg, altura 0,5–2,5 m, idade 5–110 anos.
- Níveis de atividade: sedentário, leve, moderado, intenso e muito intenso.

### 2. Diagnóstico
- IMC calculado e classificado pelas **faixas da OMS para adultos**:

| IMC | Classificação |
|---|---|
| menor que 18,5 | Abaixo do peso |
| 18,5 a 24,9 | Peso normal |
| 25 a 29,9 | Sobrepeso |
| 30 a 34,9 | Obesidade grau I |
| 35 a 39,9 | Obesidade grau II |
| 40 ou mais | Obesidade grau III |

- Barra visual segmentada por faixa, com marcador na posição do IMC.
- Faixa de peso normal para a sua altura (em kg) e quanto falta, ou sobra, para chegar nela.
- Nota sobre as limitações do IMC (não distingue músculo de gordura, ignora idade e sexo).

### 3. Objetivo
- Escolha entre **perder peso**, **manter peso** ou **ganhar peso**.
- O app **sugere** o objetivo mais adequado ao seu IMC e já preenche um **peso-alvo sugerido**, que pode ser editado.
- **Prazo em semanas é opcional**: em branco, o app usa o ritmo recomendado.
- Objetivos incompatíveis com o seu IMC ficam desabilitados, com o motivo na tela.

### 4. Plano
A tela final é dividida em abas:

- **Resumo:** objetivo, peso atual e alvo, IMC atual e alvo, prazo com data estimada, ritmo semanal em kg, metabolismo basal, gasto total, meta calórica diária (com o ajuste em relação ao gasto) e macronutrientes por dia.
- **Cronograma:** rotina semanal de treinos, com dia, atividade e duração, adaptada ao objetivo (perda, manutenção ou ganho).
- **Projeção:** gráfico da evolução do peso semana a semana, com a faixa de peso normal sombreada ao fundo.
- **Histórico:** todos os planos já gerados, do mais recente ao mais antigo, para acompanhar a evolução.
- **Avisos:** recomendações personalizadas e o aviso legal.

Também é possível **exportar o plano em `.txt`** e **iniciar um novo cálculo** pelos botões do rodapé.

### Extras de uso
- Tecla **Enter** avança a etapa.
- Botão **Voltar** em todas as etapas, sem perder o que foi digitado.
- Os últimos valores digitados são lembrados na próxima abertura.
- Tema escuro aplicado em toda a janela, que é redimensionável e tem textos com quebra de linha automática.
- Nitidez correta em telas de alta densidade (DPI) no Windows.

## Regras de segurança

O app recusa planos que poderiam ser inadequados:

- **Menores de 19 anos:** o IMC é exibido com aviso, mas nenhum plano é gerado, pois o IMC adulto não se aplica (usa-se percentil por idade e sexo).
- **Abaixo do peso (IMC < 18,5):** perder peso fica bloqueado.
- **IMC de 25 ou mais:** ganhar peso fica bloqueado.
- **Peso-alvo inseguro:** é recusado se resultar em IMC abaixo de 18,5 (perda) ou em IMC de 25 ou mais (ganho). A mensagem informa o limite para a sua altura.
- **Ritmo limitado:** perda de no máximo 1% do peso por semana, e ganho de no máximo 0,5%. O ritmo recomendado é 0,5% na perda e 0,25% no ganho.
- **Prazo curto demais:** é recusado, com a indicação do mínimo seguro em semanas.
- **Piso calórico:** nunca abaixo de 1.500 kcal/dia para homens e 1.200 kcal/dia para mulheres.
- **Prazo máximo:** 104 semanas (2 anos). Para metas maiores, o app pede uma meta intermediária.
- **Aviso legal:** o plano é uma estimativa e não substitui nutricionista ou médico.

## Como os cálculos funcionam

- **IMC** = peso ÷ altura².
- **Metabolismo basal (TMB)**, equação de Mifflin-St Jeor: `10 × peso + 6,25 × altura(cm) − 5 × idade`, somando 5 para homens e subtraindo 161 para mulheres.
- **Gasto total** = TMB × fator de atividade (1,2 / 1,375 / 1,55 / 1,725 / 1,9).
- **Meta calórica** = gasto total ± ajuste diário, com 1 kg ≈ 7.700 kcal. O ajuste vem do ritmo semanal (variação de peso ÷ semanas).
- **Macronutrientes:**
  - Proteína: 1,8 g/kg para perder ou ganhar e 1,4 g/kg para manter, limitada a 35% das calorias. Para IMC de 30 ou mais, usa-se como referência o peso correspondente a IMC 25.
  - Gorduras: 25% das calorias.
  - Carboidratos: o restante.
- **Projeção:** linear, do peso atual até o peso-alvo no prazo definido.

## Dados salvos

O app cria automaticamente a pasta `dados/` ao lado do `main.py`:

- `perfil.json`: últimos valores digitados.
- `historico.json`: um registro por plano gerado (data, peso, altura, IMC, categoria, objetivo, peso-alvo, prazo e meta calórica), até 500 registros.

Se não for possível gravar (ex.: pasta sem permissão), o app continua funcionando e mostra um aviso com o caminho. A pasta `dados/` está no `.gitignore`, pois contém dados pessoais.

## Estrutura do projeto

```
imc_planner/
├── main.py              # ponto de entrada
├── core/                # regras puras, sem interface (testáveis)
│   ├── imc.py           # cálculo, faixas e classificação
│   ├── metabolismo.py   # TMB, níveis de atividade, sexo
│   ├── plano.py         # objetivos, restrições, plano, macros, cronograma
│   ├── relatorio.py     # exportação em texto
│   ├── storage.py       # perfil e histórico em JSON
│   └── validacao.py     # leitura e formatação de números (pt-BR)
├── ui/                  # interface tkinter/ttk
│   ├── app.py           # janela e assistente de 4 etapas
│   ├── tema.py          # tema escuro
│   └── widgets.py       # barra de IMC, gráfico, rótulo com quebra
├── tests/
│   └── test_core.py     # 32 testes do núcleo
└── dados/               # criada em tempo de execução
```

## Limitações

- O IMC não distingue massa muscular de gordura e não considera composição corporal. Atletas podem ser classificados como sobrepeso.
- Todas as estimativas (TMB, 7.700 kcal/kg, projeção linear) são aproximações populacionais; o resultado real varia de pessoa para pessoa.
- Não substitui avaliação profissional, principalmente em caso de doenças, uso de medicamentos, gravidez ou amamentação.
