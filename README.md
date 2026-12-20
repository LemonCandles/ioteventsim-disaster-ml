# IoTEventSim-DisasterML

Cenários de desastre em uma rede IoT simulada, datasets rotulados e modelos de aprendizado de máquina que reconhecem em que fase do desastre o ambiente está.

Repositório do Trabalho de Conclusão de Curso:

> **Modelagem preditiva de desastres naturais integrando algoritmos de aprendizado de máquina e simulações de IoT (IoTSim)**

**Todas as explicações estão na [documentação do projeto](referencias/documentacao.md).** Este README traz só o resumo e os comandos.

## Autoria

- Cassio Lima Silva
- Orientador: Rodrigo Sanches Miani

Bacharelado em Ciência da Computação, Faculdade de Computação (FACOM), Universidade Federal de Uberlândia (UFU).

## Visão geral

Os dados vêm do [IoTEventSim](https://github.com/paulo-coelho/iot-sim), usado sem alterações: sensores de temperatura, pressão e bateria são consultados por gateways enquanto um roteiro de eventos degrada o ambiente e a rede. O repositório reúne:

- os cenários, com os planos, os geradores e as configurações de cada execução;
- os scripts que coletam as simulações e montam o dataset rotulado;
- o dataset da versão atual;
- os notebooks de análise e de aprendizado de máquina, com as figuras e as tabelas;
- uma ferramenta para criar, coletar e avaliar cenários próprios, sem mexer em código.

```text
Planos dos cenários (JSON)
            |
            v
Configurações de cada execução
            |
            v
Simulação e coleta (IoTEventSim)
            |
            v
Dataset rotulado e conferido (CSV)
            |
            v
Treino e avaliação dos modelos
```

## Dataset

| Propriedade | v3 | v3_ineditas |
|:--|--:|--:|
| Uso | Treino, comparação e escolhas | Só a medida final |
| Execuções | 72 | 40 |
| Sequências de fases diferentes | 8 | 8 |
| Execuções por sequência | 9 | 5 |
| Sensores por execução | 8 a 12 | 8 a 12 |
| Gateways por execução | 2 | 2 |
| Colunas | 26 | 26 |

Cada linha é uma consulta de um gateway a um sensor, com ou sem resposta. O rótulo é a fase do ambiente naquele instante:

| Rótulo | Fase |
|:--|:--|
| `normal` | Funcionamento de referência |
| `pre_disaster` | Degradação inicial |
| `disaster` | Período crítico |
| `post_disaster` | Recuperação parcial |

A v1 e a v2, usadas nos primeiros notebooks, não estão no repositório: os comandos abaixo as geram de novo. Veja o [dicionário das colunas](referencias/documentacao.md#84-dicionário-das-colunas) e as [regras de rotulagem](referencias/documentacao.md#6-rotulagem).

## Estrutura

```text
ioteventsim-disaster-ml/
├── reproduzir.py            executa cada etapa do trabalho
├── pyproject.toml, uv.lock  ambiente dos notebooks e dos testes
├── cenarios/
│   ├── modelos/             sensor normal e eventos, no formato do simulador
│   ├── v1/                  configuração escrita à mão
│   ├── v2/ v3/              plano, gerador e configurações de cada versão
│   └── v3_ineditas/         plano e configurações das execuções inéditas
├── dataset/
│   ├── coletar_dados.py     executa as simulações
│   ├── organizar_dados.py   rotula e confere as coletas
│   ├── dataset_proprio.py   prepara um cenário próprio
│   └── v3/ v3_ineditas/     dataset.csv e execucao.json
├── modelos/
│   ├── 01 a 06 (.ipynb)     análises e modelos
│   ├── *.py                 funções comuns aos notebooks
│   └── resultados/          figuras e tabelas de cada notebook
├── testes/                  testes automáticos do código
└── referencias/             documentação, manual do simulador e monografia
```

O simulador fica em `iot-sim-main/`, baixado na instalação, e não faz parte deste repositório.

## Requisitos

| Para | É preciso |
|:--|:--|
| Executar os notebooks e os testes | [uv](https://docs.astral.sh/uv/), que instala o Python 3.13 e as bibliotecas nas versões de `uv.lock` |
| Organizar as coletas | Python 3.12 ou mais recente |
| Instalar o simulador | `git` e `uv` |
| Gerar cenários | Python 3.12 ou mais recente, o simulador, `jq` e `bc` |
| Coletar | Linux, o simulador e o broker Mosquitto em `localhost:1883` |

Não é preciso GPU. Os tempos abaixo são de um notebook com Ryzen 5 3500U (4 núcleos) e 6 GB de RAM.

## Instalação

```bash
git clone https://github.com/LemonCandles/ioteventsim-disaster-ml.git
cd ioteventsim-disaster-ml
python3 reproduzir.py simulador                   # baixa o IoTEventSim na versão usada
python3 reproduzir.py testes                      # confere o código, menos de 1 min
sudo systemctl start mosquitto                    # broker usado nas coletas
python3 reproduzir.py dataset teste --test        # simulação curta de verdade, cerca de 8 min
```

## Reproduzir o trabalho

Tudo, da coleta aos resultados, em cerca de 13 h (estimativa):

```bash
python3 reproduzir.py coleta todas && python3 reproduzir.py resultados
```

Se parar no meio, repita o comando: o que já foi coletado ou treinado não é refeito. Por etapa:

| Etapa | Comando | Tempo | Resultado |
|:--|:--|:--|:--|
| Cenários | `python3 reproduzir.py cenarios` | 1 min | `cenarios/v3/configuracoes/` |
| Coleta | `python3 reproduzir.py coleta` | 3h30 | `dataset/v3/coleta/` |
| Organização | `python3 reproduzir.py organizar` | 1 min | `dataset/v3/dataset.csv` |
| Modelos | `python3 reproduzir.py modelos` | 7 h (estimativa) | `modelos/resultados/` |

- As três primeiras valem para a v3. Para outra versão, acrescente o nome: `v1`, `v2`, `v3_ineditas` ou `todas`. A v1 não tem a etapa `cenarios`: a configuração dela foi escrita à mão.
- Os notebooks leem todas as versões. Para executar só alguns: `python3 reproduzir.py modelos 05 06`.
- A coleta confere cada execução e refaz uma vez as que falharem. Para coletar uma de novo, apague a pasta dela em `dataset/v3/coleta/`.
- `python3 reproduzir.py --help` lista todas as etapas.

## Criar o seu próprio cenário

```bash
python3 reproduzir.py cenario ~/meu_cenario       # cria os JSONs para editar
python3 reproduzir.py dataset ~/meu_cenario       # confere, coleta e gera o dataset, cerca de 1h10
python3 reproduzir.py avaliar ~/meu_cenario       # testa nele os modelos treinados na v3
```

O que cada campo faz está no [passo a passo](referencias/documentacao.md#27-criar-o-seu-próprio-cenário).

## Modelos

| Notebook | O que faz |
|:--|:--|
| `01_analise_exploratoria` | Analisa a v1 |
| `02_modelos_iniciais` | Treina os primeiros modelos na v1 |
| `03_comparacao_versoes` | Compara a v1 com a v2 |
| `04_comparacao_modelos` | Compara sete modelos na v2, com e sem janelas de tempo |
| `05_composicao_estados` | Testa na v3 sequências de fases que o modelo não viu |
| `06_janelas_temporais` | Compara tamanhos de janela e mede a configuração final nas execuções inéditas |

Os modelos são Random Forest, SVM, Gradient Boosting, XGBoost, Regressão Logística, KNN e Árvore de Decisão, com os parâmetros em [classificadores.py](modelos/classificadores.py), além de uma regra de limiares como referência. Da v2 em diante, o resultado principal vem sempre de execuções que o modelo não viu no treino. Os resultados estão na [seção 9 da documentação](referencias/documentacao.md#9-modelos-e-resultados) e em `modelos/resultados/`.

## O que sai igual ao reproduzir

| O quê | Sai igual? |
|:--|:--|
| Cenários | Sim: a semente é fixa |
| Dataset, a partir das mesmas coletas | Sim |
| Resultados, a partir do mesmo dataset | Sim |
| Leituras de uma coleta nova | Não: o simulador sorteia cada leitura sem semente |

## Limites

Os dados são sintéticos e não foram calibrados com medições de um desastre real. Servem para comparar métodos em condições controladas, e não para emitir alertas. Os demais limites estão na [seção 10 da documentação](referencias/documentacao.md#10-limites).

## Citação

Se usar o dataset ou o código, cite o Trabalho de Conclusão de Curso.
