# Documentação do projeto

Todas as explicações do trabalho em um só lugar: os cenários, a rotulagem, a coleta, o dataset, os modelos e os resultados. Os comandos para executar cada etapa estão no [README](../README.md).

- [1. Visão geral](#1-visão-geral)
  - [1.1 Quem faz cada etapa](#11-quem-faz-cada-etapa)
  - [1.2 As três versões](#12-as-três-versões)
  - [1.3 O que dá para reproduzir](#13-o-que-dá-para-reproduzir)

## 1. Visão geral

O simulador produz as leituras, e o projeto produz o dataset. Nenhum dado é real: o simulador sorteia cada leitura dentro de faixas que o projeto definiu.

> 🟦 **SIMULADOR**: feito por terceiros, o IoTEventSim, de [paulo-coelho/iot-sim](https://github.com/paulo-coelho/iot-sim). Usado sem alterações, na versão `87015b6`.
>
> 🟩 **PROJETO**: feito neste TCC.

### 1.1 Quem faz cada etapa

| Ordem | Etapa | De quem é | Com o quê |
|:--|:--|:--|:--|
| 1 | Definir os cenários: fases, faixas de valores, falhas e horários | 🟩 **PROJETO** | `cenarios/` (os arquivos dos sensores são gravados pelo `generate-config.sh`, do simulador) |
| 2 | Simular os sensores e sortear as leituras | 🟦 SIMULADOR | `iot-sim-batch` |
| 3 | Enviar os eventos aos sensores na hora marcada | 🟦 SIMULADOR | `ev-man` |
| 4 | Consultar os sensores e gravar as respostas | 🟦 SIMULADOR | `iot-gw` |
| 5 | Iniciar, cronometrar e encerrar os programas acima | 🟩 **PROJETO** | `coletar_dados.py` |
| 6 | Pré-processar os campos, calcular atributos, rotular e conferir | 🟩 **PROJETO** | `organizar_dados.py` |
| 7 | **Dataset rotulado** | 🟩 **PROJETO** | `dataset.csv` |

### 1.2 As três versões

| | Versão 1 (`thermal-event-v1`) | Versão 2 (`thermal-event-v2`) | Versão 3 (`thermal-event-v3`) |
|:--|:--|:--|:--|
| Execuções | 1 | 8 (7 com desastre, 1 sem desastre) | 72 (54 com desastre, 18 sem desastre) |
| Sequência de estados | Ciclo completo | Ciclo completo, ou só normal | 8 composições, com 9 execuções cada |
| Sensores | 10 (5 por gateway) | 8 a 12 (4 a 6 por gateway) | Como na v2 |
| Carga inicial | 94–100% | 60–100%, sorteada por sensor | Como na v2 |
| Duração das fases | 300 s cada | 210–360 s, sorteada por fase e execução | Como na v2; a linha de base dura 600–900 s |
| Papéis | Fixos e iguais nos dois grupos | Sorteados: afetados pela proximidade de um epicentro | Como na v2 |
| Intensidade | Única | 0,7 a 1,3 da v1, com variação entre sensores | Como na v2, distribuída em três faixas |
| Perturbações benignas | Nenhuma | Congestionamentos de rede e aquecimentos locais no estado normal | Como na v2, só na primeira fase normal |

A versão atual é a **v3**, acompanhada da `v3_ineditas`: 40 execuções do mesmo gerador, usadas só para medir a configuração final (seção 3.5). A v1 permitia que os modelos acertassem a fase só pelo nível de bateria (o *efeito relógio*) e não permitia testar em execuções novas; a v2 resolveu isso, mas repetia sempre a mesma sequência de estados, que a v3 varia. As justificativas estão nas seções 3 a 5.

### 1.3 O que dá para reproduzir

| O quê | Sai igual? | Por quê |
|:--|:--|:--|
| Cenários | Sim | A mesma semente produz os mesmos arquivos de configuração |
| CSV a partir da coleta bruta | Sim | Dos mesmos registros (`dataset/*/coleta/`, que não são versionados), o script gera o mesmo arquivo; os hashes estão em `dataset/*/execucao.json` |
| Resultados dos notebooks | Sim | As sementes são fixas, e o Random Forest prevê com um núcleo: com vários, a ordem das somas muda e pode inverter um empate |
| Leituras de uma nova coleta | Não | O simulador sorteia leituras, perdas e atrasos sem semente fixa: as faixas são as mesmas, os valores não |
