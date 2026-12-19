# Documentação do projeto

Todas as explicações do trabalho em um só lugar: os cenários, a rotulagem, a coleta, o dataset, os modelos e os resultados. Os comandos para executar cada etapa estão no [README](../README.md).

- [1. Visão geral](#1-visão-geral)
  - [1.1 Quem faz cada etapa](#11-quem-faz-cada-etapa)
  - [1.2 As três versões](#12-as-três-versões)
  - [1.3 O que dá para reproduzir](#13-o-que-dá-para-reproduzir)
- [2. Cenários](#2-cenários)
  - [2.1 Fenômeno e limites da representação](#21-fenômeno-e-limites-da-representação)
  - [2.2 As quatro fases e o sorteio das leituras](#22-as-quatro-fases-e-o-sorteio-das-leituras)
  - [2.3 Valores de cada fase](#23-valores-de-cada-fase)
  - [2.4 Sensores afetados e falhas](#24-sensores-afetados-e-falhas)
  - [2.5 De onde saíram esses valores](#25-de-onde-saíram-esses-valores)
  - [2.6 Arquivos dos cenários](#26-arquivos-dos-cenários)
- [3. Versão 3: composições diferentes](#3-versão-3-composições-diferentes)
  - [3.1 Composições](#31-composições)
  - [3.2 Intensidade e evolução das fases](#32-intensidade-e-evolução-das-fases)
  - [3.3 Diferenças em relação à v2](#33-diferenças-em-relação-à-v2)
  - [3.4 Formas de avaliar](#34-formas-de-avaliar)
  - [3.5 Avaliação em execuções inéditas](#35-avaliação-em-execuções-inéditas)
- [4. Versão 2: execuções diferentes entre si](#4-versão-2-execuções-diferentes-entre-si)
  - [4.1 Diagnóstico da versão 1](#41-diagnóstico-da-versão-1)
  - [4.2 O que muda e por quê](#42-o-que-muda-e-por-quê)
  - [4.3 Execuções geradas](#43-execuções-geradas)
- [5. Versão 1: uma execução fixa](#5-versão-1-uma-execução-fixa)
  - [5.1 Topologia e papéis](#51-topologia-e-papéis)
  - [5.2 Parâmetros](#52-parâmetros)
  - [5.3 Cronograma](#53-cronograma)
- [6. Rotulagem](#6-rotulagem)
  - [6.1 Regras temporais](#61-regras-temporais)
  - [6.2 Exemplos de fronteira](#62-exemplos-de-fronteira)
  - [6.3 Fase global, dispositivo e disponibilidade](#63-fase-global-dispositivo-e-disponibilidade)
  - [6.4 Confirmação do roteiro](#64-confirmação-do-roteiro)
  - [6.5 Atributos e prevenção de vazamento](#65-atributos-e-prevenção-de-vazamento)
  - [6.6 Detecção, e não antecipação](#66-detecção-e-não-antecipação)
- [7. Coleta e organização](#7-coleta-e-organização)
  - [7.1 Coleta](#71-coleta)
  - [7.2 Mapa ao vivo do simulador](#72-mapa-ao-vivo-do-simulador)
  - [7.3 Restrições do simulador](#73-restrições-do-simulador)
  - [7.4 Organização e conferência](#74-organização-e-conferência)
- [Anexo: execuções da versão 3](#anexo-execuções-da-versão-3)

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

## 2. Cenários

### 2.1 Fenômeno e limites da representação

O cenário é um **evento térmico sintético com degradação da infraestrutura IoT**. Ele representa, de forma simplificada, o aquecimento do ambiente monitorado durante um incidente semelhante a um incêndio: as faixas de temperatura aumentam, a comunicação se degrada, o consumo energético cresce e parte dos dispositivos deixa de responder. Após o período crítico, há recuperação da comunicação e redução do aquecimento, com perdas permanentes de disponibilidade em alguns nós.

A escolha aproveita os componentes já implementados no simulador — temperatura, pressão, rede e bateria — e começa por um cenário simples e documentado. Os valores são hipóteses de configuração, **sem calibração física** ou validação meteorológica. Não representam limiares oficiais de incêndio nem critérios de alerta da Defesa Civil. O simulador não modela combustão, propagação do fogo, chuva, vento, umidade, fumaça ou danos estruturais.

A pressão permanece entre 1000 e 1020 em todas as fases (os eventos não a alteram), como variável auxiliar sem relação programada com o incidente. A anotação em hPa segue a convenção dos exemplos; o simulador trabalha com números sem validar unidades. As temperaturas em °C também são uma convenção desta especificação.

Sensor e infraestrutura são alterados pelo mesmo roteiro de eventos. Portanto, uma associação aprendida por um modelo refletirá inicialmente esse roteiro. Demonstrar utilidade em dados reais exigirá calibração e avaliação adicionais.

### 2.2 As quatro fases e o sorteio das leituras

| Fase | O que representa |
|:--|:--|
| `normal` | Referência de funcionamento: leituras e rede estáveis, com perdas isoladas |
| `pre_disaster` | Degradação inicial: mais calor, mais consumo e rede mais lenta |
| `disaster` | Período crítico: calor intenso, consumo acelerado, perdas e sensores que param |
| `post_disaster` | Ambiente em recuperação, não restaurado: a carga perdida não volta, e os sensores esgotados continuam fora |

As falhas não criam uma quinta classe: são manifestações do desastre. E um erro de rede isolado não transforma uma consulta em desastre.

O simulador faz o sorteio, e o projeto define os limites dele:

| Passo | 🟦 O que o simulador faz | 🟩 O que o projeto define |
|:--|:--|:--|
| 1. Bateria | Recusa a consulta se a carga chegou a zero | Carga inicial |
| 2. Perda | Sorteia se a consulta fica sem resposta; o gateway espera até 15 s e registra a falha | Percentual de perda |
| 3. Consumo | Desconta uma parcela da bateria por consulta atendida e outra a cada 60 s em repouso | As duas taxas de descarga |
| 4. Atraso | Escolhe uma das duas faixas de atraso e sorteia um valor dentro dela | Faixas e chance de cada uma |
| 5. Leituras | Sorteia temperatura e pressão, com a mesma chance para qualquer valor da faixa | Faixas de temperatura e pressão |

Quando uma fase começa, o sensor afetado recebe um evento com os novos valores:

| Parâmetro | Como muda durante a transição |
|:--|:--|
| Temperatura, perda e consumo | Aos poucos, em linha reta, até o valor da nova fase |
| Atraso | De uma vez, na metade da transição |

As leituras não têm memória: cada uma é sorteada de novo na faixa em vigor. Por isso, o aumento na transição é gradual na faixa, e não em cada leitura.

### 2.3 Valores de cada fase

Todos os valores desta seção foram definidos pelo projeto. Na v2 e na v3, eles estão em arquivos JSON: o sensor normal e os eventos em `cenarios/modelos/`, no formato do simulador, e os sorteios no `disaster-plan.json` de cada versão.

**Estado normal.** Cada sensor recebe valores próprios, sorteados uma vez por execução (versões 2 e 3):

| Parâmetro | Valor |
|:--|:--|
| Sensores por gateway | 4 a 6, com 2 gateways |
| Posição | Até cerca de 550 m do centro de cada grupo: (−18,9186; −48,2772) e (−18,9246; −48,2732), em Uberlândia |
| Carga inicial | 60% a 100% |
| Temperatura | Mínimo de 19 a 21 °C e máximo de 31 a 33 °C |
| Pressão | 1000 a 1020 hPa, em todas as fases |
| Perda | 1% |
| Atraso | 0,02 a 0,12 s em 90% das consultas; 0,12 a 0,50 s nas demais |
| Descarga em repouso | 0,01 a 0,03 p.p. por minuto |
| Descarga por consulta | 0,005 a 0,015 p.p. |

**Fases do desastre.** Valores de um sensor afetado com intensidade `i`. A coluna entre parênteses mostra o resultado com `i = 1`.

| Parâmetro | Pré-desastre (`i = 1`) | Desastre (`i = 1`) | Pós-desastre (`i = 1`) |
|:--|:--|:--|:--|
| Temperatura mínima (°C) | 22 + 4`i` (26) | 26 + 8`i` (34) | 20 + 5`i` (25) |
| Temperatura máxima (°C) | 32 + 8`i` (40) | 36 + 16`i` (52) | 31 + 8`i` (39) |
| Perda (%) | 8`i` (8) | 35`i`, no máximo 60 (35) | 10`i` (10) |
| Descarga em repouso (p.p./min) | 0,2`i` (0,2) | 4`i` (4) | 0,5 |
| Descarga por consulta (p.p.) | 0,06`i` (0,06) | 0,1`i` (0,1) | 0,04 |
| Atraso mais comum (s, vezes `i`) | 0,10 a 0,60, em 80% | 0,80 a 1,80, em 75% | 0,15 a 0,60, em 70% |
| Atraso menos comum (s, vezes `i`) | 0,60 a 1,50, em 20% | 2,00 a 4,00, em 25% | 0,60 a 1,40, em 30% |

A intensidade de cada execução fica entre 0,7 e 1,3, e cada sensor afetado a multiplica por um valor entre 0,85 e 1,15. Na versão 1, todos os sensores afetados usam `i = 1`, e a descarga no desastre é o dobro (8 p.p./min em repouso e 0,2 p.p. por consulta). Ela foi reduzida na v2 porque, com cargas iniciais a partir de 60%, os sensores se esgotariam sem planejamento. O quanto cada valor varia com a intensidade está em `intensity.effect`, no `disaster-plan.json`.

**Tempo.**

| Parâmetro | Valor |
|:--|:--|
| Duração de cada fase | Normal, desastre e pós: 240 a 360 s. Pré: 210 a 330 s. Execuções só normais da versão 3: 600 a 900 s |
| Tempo até a fase se instalar | Varia por fase e por execução; ver a seção 3.2 |
| Intervalo entre consultas | 5 s por sensor, mais longo quando há falha |

### 2.4 Sensores afetados e falhas

Em cada execução, um epicentro é sorteado entre os dois grupos (±0,006° em torno do ponto médio). Em cada gateway, de 2 até *n* − 1 sensores mais próximos do epicentro são afetados, e os demais são controles — sempre há ao menos um controle por grupo. Entre os afetados de cada gateway, um sofre falha energética com probabilidade 0,5 e outro sofre falha de rede com probabilidade 0,6; os restantes passam por degradação. Toda execução com desastre tem pelo menos uma falha. O papel de cada sensor fica em `roles.json`, usado apenas na auditoria (coluna `device_role` do dataset).

| Situação | Como é configurada | Papel ou evento |
|:--|:--|:--|
| Sensor não afetado | Continua com os valores normais | `control` |
| Sensor afetado | Recebe os valores de cada fase | `degradation` |
| Falha energética | Descarga de 120 p.p./min durante o desastre: a bateria acaba em até 60 s e o sensor não volta | `energy_failure` |
| Falha de rede | Perda de 100% por 40 a 90 s durante o desastre | `network_failure` |
| Congestionamento sem desastre | Perda de 30% a 60% e atraso de 0,3 a 2,5 s, por 40 a 80 s, na fase normal | `Benign congestion` |
| Aquecimento sem desastre | Temperatura mínima de 29 a 33 °C e máxima 8 a 12 °C acima, por 40 a 80 s, na fase normal | `Benign heating` |

**Falha energética.** O simulador desconta o consumo em repouso a cada 60 s desde o início do servidor, então a bateria não zera necessariamente no instante do evento. Depois do esgotamento, o sensor recusa GET e POST com `5.03 Service Unavailable`. A falha é permanente dentro da execução; reiniciar o processo inicia uma nova execução com a carga inicial do JSON.

**Falha de rede.** O descarte se aplica ao GET, e o sensor continua recebendo eventos. No fim, ele volta aos parâmetros do evento anterior, sem recuperar a carga consumida. Nos eventos de falha, `delay_profiles: []` preserva o perfil de atraso atual; não elimina o atraso.

**Perturbações benignas.** São os dois últimos casos da tabela. Existem para que uma falha de rede isolada ou uma leitura quente isolada não sejam, por si sós, sinal de desastre: o congestionamento não muda a temperatura, o aquecimento não muda a rede, e o rótulo continua `normal`.

| Execução | Congestionamentos | Aquecimentos |
|:--|:--|:--|
| Com outras fases além da normal | 1 ou 2, com probabilidade 0,7 | 1, com probabilidade 0,6 |
| Só normal | 2 ou 3 | 1 ou 2 |

### 2.5 De onde saíram esses valores

| Valor | Origem |
|:--|:--|
| Faixas de cada fase | 🟩 Escolhidas no projeto para representar um evento semelhante a um incêndio. **Não foram calibradas com medições de um desastre real** |
| Pressão de 1000 a 1020 hPa | 🟦 Faixa padrão do simulador |
| Região de Uberlândia | 🟦 Coordenada usada no manual do simulador |
| Variações entre execuções | 🟩 Sorteadas pelos geradores de `cenarios/`, com semente fixa: 20261015 na versão 2 e 20261214 na versão 3 |
| Evolução das fases e faixas de intensidade | 🟩 Na versão 3, seguem uma tabela planejada para equilibrar os casos |

### 2.6 Arquivos dos cenários

| Arquivo ou pasta | Para que serve |
|:--|:--|
| `cenarios/modelos/` | Sensor normal (`device-model.json`) e eventos (`event-*.json`) da v2 e da v3, no formato do simulador e com os valores de intensidade 1 |
| `cenarios/v2/` e `cenarios/v3/` | O plano (`disaster-plan.json`), com sequências, durações, intensidades, topologia e probabilidades, e o gerador (`gerar_cenarios.py`), que sorteia as execuções a partir do plano e de uma semente |
| `cenarios/v3_ineditas/` | O plano das 40 execuções inéditas (seção 3.5); usa o gerador da v3 |
| `cenarios/ferramentas_cenarios.py` | Funções comuns aos dois geradores |
| `cenarios/verificar_cenarios.py` | Confere as configurações com os carregadores do próprio simulador; os geradores o chamam no fim |
| `cenarios/v*/configuracoes/` | As execuções de cada versão. As da v1 foram escritas à mão |

Cada execução, em `configuracoes/run-XX/`, tem a mesma estrutura nas três versões, com os nomes usados pelo simulador:

| Arquivo ou pasta | Para que serve |
|:--|:--|
| `devices/device-01-0001.json`… | Um JSON por sensor (gateway 01, sensor 0001), no estado inicial: normal, exceto para os sensores afetados nas execuções da v3 que começam em outra fase. |
| `devices-01.json` e `devices-02.json` | Lista de sensores que cada gateway consulta. |
| `schedule.json` | Instante em que cada sensor recebe cada evento. |
| `roles.json` | Papel de cada sensor: controle, degradação, falha energética ou falha de rede. |
| `phases.csv` | Início, fim e transição de cada fase da execução. |

O `summary.json`, ao lado das execuções, guarda o que foi sorteado em cada uma, o intervalo entre consultas e o aquecimento da coleta.

Os arquivos de `modelos/` também funcionam sem os geradores. Com um sensor ligado, o comando do simulador aplica um evento na hora: `iot-client coap://127.0.0.1:5001/device/data cenarios/modelos/event-disaster.json`.

Os JSONs são validados pelos carregadores do simulador (`load_configs` e `load_schedule`) e pelos nomes dos campos de `DeviceConfig` e `EventConfig`, porque o simulador ignora em silêncio um campo com nome errado. Também são conferidos: portas e UUIDs únicos, pesos dos perfis de atraso que somam 100, listas dos gateways iguais aos sensores definidos, controles sem eventos de desastre, sensores com falha energética sem eventos posteriores, cada falha só no sensor com o papel dela e eventos transitórios que terminam antes do evento seguinte no mesmo sensor.

## 3. Versão 3: composições diferentes

Na v2, as sete execuções com desastre percorrem sempre o mesmo ciclo: normal, pré-desastre, desastre e pós-desastre. Um modelo pode ter bom resultado nela sem que se saiba se reconhece cada estado ou se depende dessa sequência. A v3 varia a **composição** das execuções: quais estados aparecem, em que ordem e em qual deles a execução começa. O fenômeno, os parâmetros de cada fase, os papéis, o epicentro, as falhas, a coleta e a rotulagem são os da v2. As 72 execuções estão no [anexo](#anexo-execuções-da-versão-3).

### 3.1 Composições

As composições e todos os valores sorteados estão em `disaster-plan.json`. Na tabela de execuções, as sequências aparecem pelo código, que é o valor gravado em `configuracoes/summary.json`.

| Código | Sequência | O que testa |
|:--|:--|:--|
| `normal` | normal | Linha de base e alarmes falsos |
| `normal_disaster` | normal → desastre | Desastre súbito, sem aviso |
| `alert_without_disaster` | normal → pré → normal | Pré-desastre que não evolui |
| `without_recovery` | normal → pré → desastre | Execução que termina na fase crítica |
| `sudden_with_recovery` | normal → desastre → pós | Recuperação sem ter havido pré-desastre |
| `full_cycle` | normal → pré → desastre → pós | Referência: a sequência da v2 |
| `start_in_pre_disaster` | pré → desastre | Começo fora do normal |
| `start_in_disaster` | desastre → pós | Começo na fase crítica |

Cada composição tem nove execuções, com sementes diferentes. A numeração é intercalada: as execuções 01 a 08 têm uma de cada composição, assim como 09 a 16, e assim por diante, até 65 a 72. Como a coleta é feita nesses nove lotes, nenhuma composição fica associada a um momento da coleta.

### 3.2 Intensidade e evolução das fases

A intensidade e a evolução de cada execução seguem uma tabela fixa (`planned_runs`, em `disaster-plan.json`). Dentro de cada faixa, o valor é sorteado.

As faixas de intensidade são baixa (0,7 a 0,9), média (0,9 a 1,1) e alta (1,1 a 1,3). A evolução é a parte da fase até os parâmetros dela serem atingidos:

| Fase | Evolução | Parte da fase | O que representa |
|:--|:--|:--|:--|
| Pré-desastre | Rápida | 15% a 30% | Agravamento brusco, seguido de um longo período já desenvolvido |
| | Gradual | 40% a 70% | A evolução da v2 |
| | Lenta | 80% a 100% | Sinais fracos durante quase toda a fase |
| Desastre | Brusca | 20 a 45 s (6% a 18%) | A evolução da v2 |
| | Progressiva | 25% a 45% | Agravamento em etapas |
| Pós-desastre | Livre | 60 a 150 s (18% a 54%) | A evolução da v2 |
| | Rápida | 15% a 30% | Recuperação rápida |
| | Lenta | 50% a 70% | Recuperação demorada |
| Primeira fase fora do normal | Desenvolvido | Desde o início | Execuções que começam em pré-desastre ou em desastre |

O desastre não tem evolução lenta como a do pré-desastre. O rótulo muda no início da transição; com uma transição quase do tamanho da fase, haveria minutos rotulados `disaster` com leituras ainda normais.

**Equilíbrio.** Em cada composição com pré-desastre ou desastre, três execuções têm intensidade baixa, três média e três alta, e as evoluções são distribuídas entre as faixas:

| Fase | Evolução | Baixa | Média | Alta |
|:--|:--|--:|--:|--:|
| Pré-desastre | Rápida, gradual ou lenta (cada uma) | 3 | 3 | 3 |
| Desastre | Brusca | 8 | 7 | 8 |
| | Progressiva | 7 | 8 | 7 |
| Pós-desastre | Rápida, livre ou lenta (cada uma) | 3 | 3 | 3 |

Assim, o efeito da evolução não se confunde com o da intensidade. Cada repetição, que é também um lote de coleta, mistura as três faixas e todas as evoluções. O plano foi definido depois de uma primeira coleta da v3, com as mesmas composições e faixas, em que parte das execuções era sorteada livremente: nela, por exemplo, sete das nove recuperações livres tinham intensidade média. Essa coleta foi descartada e nenhuma execução dela está no dataset.

### 3.3 Diferenças em relação à v2

| Situação | Como é simulada |
|:--|:--|
| Começo fora do normal | Os sensores afetados já são ligados com os parâmetros da primeira fase (`devices/*.json`), sem evento de entrada. Os controles começam normais. |
| Volta ao normal | O evento do pré-desastre é do tipo `transient`: ao fim da fase, o próprio simulador leva o sensor de volta aos parâmetros originais, em 60 a 150 s. Durante a volta, o `event_name` continua `Pre-disaster`. |
| Execução sem desastre | Não há falha energética nem falha de rede: os sensores afetados têm papel `degradation`. |
| Falhas no desastre progressivo | As falhas energética e de rede só ocorrem depois que a transição termina, porque um evento novo cancelaria a transição em andamento. |
| Execução que termina no desastre | A falha de rede acaba pelo menos 90 s antes do fim, para que a volta do sensor possa ser verificada. |
| Duração da linha de base | 600 a 900 s (na v2, 1200 s), para a classe `normal` não dominar o dataset. |
| Perturbações benignas | Só na primeira fase normal. Duas execuções da linha de base (01 e 25) não têm nenhuma. |
| Carga inicial | Sorteada como na v2. Se o consumo previsto puder esgotar um sensor afetado sem falha planejada, a carga é sorteada de novo acima desse consumo, com 5 p.p. de folga. |
| Aquecimento da coleta | 120 s em vez de 60 s (`warmup_s`, no plano): sensores que já começam degradados perdem mais consultas, e o gateway só grava depois da primeira resposta válida. |

### 3.4 Formas de avaliar

A composição, registrada em `configuracoes/summary.json`, é um dado do roteiro: serve para separar treino e teste e para analisar erros, nunca como atributo. Há duas formas de avaliar:

- **execução nova:** o modelo viu outras execuções da mesma composição;
- **composição nova:** as nove execuções da composição ficam fora do treino.

### 3.5 Avaliação em execuções inéditas

As escolhas de método (tamanho da janela, por exemplo) são feitas com as 72 execuções da v3. Medir a configuração vencedora nelas mesmas é um pouco otimista, porque ela pode ter vencido também por sorte. Por isso, a medida final usa 40 execuções que não participaram de nenhuma escolha, com plano (`cenarios/v3_ineditas/`) e dataset (`dataset/v3_ineditas/`) próprios.

| | v3 | v3_ineditas |
|:--|:--|:--|
| Execuções por composição | 9 | 5 |
| Semente | 20261214 | 20262000: nenhuma execução repete uma semente da v3 |
| Intensidade | Três execuções de cada faixa por composição | Uma ou duas de cada faixa por composição |
| Evolução do pré e do pós-desastre | Três execuções em cada faixa de intensidade | Uma ou duas em cada faixa de intensidade |

Fases, faixas de valores, falhas, perturbações, coleta e rotulagem são as mesmas.

**Por que 40.** Uma simulação com as previsões da primeira coleta da v3 mediu a chance de a avaliação confirmar, em composição nova, o ganho da janela de 30 s + 180 s sobre a de 60 s: 85% com 24 execuções e 97% com 40. Em execução nova, é de quase 100% nos dois casos. As chances são um pouco otimistas, porque a janela foi escolhida nesses mesmos dados.

**Regras, definidas antes da coleta:**

1. Só é testada a configuração com a maior média das duas avaliações na grade do Random Forest, contra a janela de 60 s.
2. O treino usa só a v3: as 72 execuções, em execução nova, ou as 63 sem a composição medida, em composição nova.
3. A medida principal é a diferença de F1 macro do Random Forest, com intervalo de 95%. O ganho é confirmado se o intervalo fica acima de zero nas duas avaliações. O SVM, a regra de limiares (seção 9.7), o atraso, os alarmes falsos por hora (seção 9.3) e as demais medidas são secundários.
4. A avaliação é feita uma única vez, e o resultado é relatado como sair. Se algo for ajustado depois dele, uma nova avaliação exige outras execuções.

A avaliação mostra se o resultado vale para novos cenários deste gerador, e não para desastres reais.

## 4. Versão 2: execuções diferentes entre si

A v2 refina o cenário da v1 a partir do que os primeiros modelos revelaram. O fenômeno, as quatro classes e a forma de rotular continuam os mesmos; o cenário deixa de ser uma única execução fixa e passa a ser um conjunto de execuções diferentes entre si.

### 4.1 Diagnóstico da versão 1

A análise da v1 (`modelos/02_modelos_iniciais.ipynb`) respondeu às perguntas de revisão do cenário:

| Pergunta | O que a v1 mostrou |
|:--|:--|
| Há exemplos suficientes em cada classe? | Sim para uma primeira análise: 21% a 28% por classe (2.062 linhas). Mas todas vêm de um único ciclo. |
| Os rótulos fazem sentido? | Sim: as fases seguem o cronograma confirmado nos registros, e as falhas aparecem onde foram programadas. |
| O cenário é fácil ou artificial demais? | Artificial em três pontos: tempos fixos, papéis idênticos e fixos nos dois grupos, e sensor e rede sempre degradados juntos. |
| Os modelos aprendem algo relevante ou uma regra trivial? | Em boa parte, uma regra trivial: **só a bateria** dá F1 macro 0,71 (completo: 0,80). |
| É preciso variar os parâmetros? | Sim: com uma execução não há como medir generalização. |

**O efeito relógio.** Todos os sensores começam com carga entre 94% e 100%, e a carga só diminui. Em um ciclo de tempos fixos, o nível de bateria indica quanto tempo se passou e, portanto, a fase. Os sensores de controle, cujas leituras são normais o tempo todo, foram classificados corretamente em 74% das consultas do pré-desastre e 67% das do desastre — o que só a bateria explica. Esse atalho não existiria em uma rede real, em que cada sensor tem uma carga diferente.

### 4.2 O que muda e por quê

| Problema na v1 | Mudança na v2 |
|:--|:--|
| Uma única execução; não há como testar em execuções novas | 8 execuções completas, cada uma com sua semente: 7 com desastre e 1 sem desastre |
| Carga inicial quase igual (94–100%) e consumo idêntico: bateria vira relógio | Carga inicial e consumo normal sorteados por sensor |
| Tempos fixos (300 s por fase): tempo e carga alinhados entre execuções | Duração e transição de cada fase sorteadas |
| Papéis fixos e espelhados (`*-0001` sempre perde energia, `*-0005` sempre é controle) | Papéis sorteados: os sensores afetados são os mais próximos de um epicentro sorteado; falhas atribuídas com probabilidade |
| 10 sensores sempre | Quantidade sorteada, de 8 a 12 |
| Intensidade única | Intensidade sorteada por execução, com variação entre os sensores |
| Falhas sempre aos 690 s | Momento das falhas e duração da falha de rede sorteados dentro do desastre |
| Sensor e rede sempre degradados juntos | Perturbações benignas no estado normal: congestionamento sem calor e aquecimento sem falha de rede |
| Toda execução contém desastre | Uma execução inteira sem desastre (só `normal`, com perturbações benignas), para medir alarmes falsos |

Os valores sorteados estão nas seções 2.3 e 2.4. O que **não** muda: o simulador e seus modelos, o intervalo de consulta de 5 s com *timeout* de 15 s, a forma de coleta com os comandos do manual, as quatro classes, a regra de rotulagem pelo tempo de envio (seção 6) e a pressão entre 1000 e 1020 hPa, mantida como atributo sem relação com o evento.

### 4.3 Execuções geradas

| Exec. | Sensores | Int. | Normal | Pré | Des. | Pós | Contr. | Degr. | Energia | Rede | Benig. |
|:--|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 01 | 4 + 6 | 1,24 | 360 | 300 | 360 | 300 | 2 | 7 | 0 | 1 | 3 |
| 02 | 5 + 5 | 0,88 | 270 | 300 | 330 | 360 | 5 | 3 | 1 | 1 | 2 |
| 03 | 4 + 4 | 0,92 | 240 | 270 | 330 | 270 | 3 | 3 | 2 | 0 | 3 |
| 04 | 6 + 5 | 0,76 | 300 | 330 | 330 | 270 | 5 | 4 | 1 | 1 | 0 |
| 05 | 5 + 5 | 1,29 | 270 | 300 | 360 | 330 | 3 | 4 | 1 | 2 | 2 |
| 06 | 6 + 6 | 0,75 | 270 | 270 | 300 | 270 | 6 | 3 | 1 | 2 | 1 |
| 07 | 6 + 5 | 1,08 | 330 | 210 | 330 | 300 | 3 | 6 | 1 | 1 | 1 |
| 08 | 5 + 6 | — | 1200 | — | — | — | 11 | 0 | 0 | 0 | 3 |

Sensores: gw-001 + gw-002. Int.: intensidade. Durações das fases em segundos. Contr., Degr., Energia e Rede: quantidade de sensores de controle, com degradação, com falha energética e com falha de rede. Benig.: perturbações benignas. O resumo completo, com transições e epicentros, está em `configuracoes/summary.json`.

## 5. Versão 1: uma execução fixa

Uma única execução percorre as quatro fases, com 300 s cada. A configuração foi escrita à mão e está em `cenarios/v1/configuracoes/run-01/`.

### 5.1 Topologia e papéis

São usados 10 dispositivos, organizados em dois grupos de cinco, com um gateway por grupo. Os dispositivos são servidores CoAP; os gateways consultam suas URIs e publicam no broker MQTT. Essa montagem fornece uma instância local de borda, agregação e publicação, sem modelagem adicional de atrasos ou recursos de uma nuvem remota.

| Elemento | Configuração |
|:--|:--|
| Host de execução | 127.0.0.1 |
| Gateway 1 | `gw-001`, dispositivos nas portas UDP 7101–7105 |
| Gateway 2 | `gw-002`, dispositivos nas portas UDP 7201–7205 |
| Recurso CoAP | `/device/data` |
| Intervalo solicitado de consulta | 5000 ms por dispositivo |
| Broker | `localhost:1883` |
| Tópicos MQTT | `/gw/run-01-001/` e `/gw/run-01-002/` |
| Duração | 1200 s, com 300 s por fase |
| Carga inicial | 94–100%, fixa por dispositivo |
| Localização | Dois agrupamentos ilustrativos próximos da coordenada de Uberlândia usada no manual |

As coordenadas são fixas e não controlam a propagação dos eventos; a seleção dos dispositivos afetados é explícita no agendamento. Os UUIDs são distintos, o que permite relacionar configurações e registros. Cada arquivo em `devices/` informa o UUID, a porta, as coordenadas e os parâmetros iniciais do sensor.

Cada grupo contém os seguintes papéis. O nome do sensor é `device-GG-NNNN`, com o grupo e o número; `*-0001` indica o primeiro sensor de cada grupo:

| Dispositivo | Papel | Durante o desastre | Pós-desastre |
|:--|:--|:--|:--|
| `*-0001` | Falha energética permanente | Recebe consumo acelerado; esgota a bateria | Continua indisponível |
| `*-0002` | Falha de rede transitória | Perda configurada em 100% por 60 s | Retoma a comunicação e recebe a recuperação |
| `*-0003` e `*-0004` | Degradação | Temperatura, rede e consumo degradados | Recuperação parcial |
| `*-0005` | Controle | Mantém os parâmetros normais | Mantém os parâmetros normais |

Assim, oito nós acompanham o incidente e dois são controles. A presença de controles evita que toda observação de uma fase global tenha obrigatoriamente valores críticos. Os mesmos papéis nos dois grupos simplificam a verificação; não constituem diversidade suficiente para avaliar generalização entre tipos de desastre.

### 5.2 Parâmetros

As tabelas descrevem os alvos dos nós afetados. Durante as transições, os valores são interpolados a partir do estado vigente, conforme a implementação. Os nós de controle mantêm o alvo normal em todo o ciclo, e as falhas especiais sobrescrevem somente os parâmetros informados em seus eventos.

| Cenário | Temperatura (°C) | Atraso (ms) | Descarte (%) | Bateria | Nós operacionais |
|:--|:--|:--|--:|:--|:--|
| `normal` | 20–32 | 20–500 | 1 | Inicial: 94–100% | 10 |
| `pre_disaster` | 26–40 | 100–1500 | 8 | Carga em redução | 10 |
| `disaster` | 34–52 | 800–4000 | 35 | Dois nós atingem 0% | 8; 6 na interrupção |
| `post_disaster` | 25–39 | 150–1400 | 10 | Residual; dois em 0% | 8 |

O atraso e o descarte são valores configurados. "Nós operacionais" descreve condições de energia e conectividade programadas, não uma garantia de resposta a todas as consultas. Os números do desastre valem após a aplicação das falhas: oito nós após o esgotamento e seis durante a interrupção transitória da rede. As faixas de temperatura se sobrepõem — 26–32 °C entre normal e pré-desastre, 34–40 °C entre pré-desastre e desastre, e grande sobreposição entre pré e pós-desastre. Uma temperatura isolada não define todas as classes.

| Alvo | Descarga em repouso (p.p./min) | Custo por GET ou POST (p.p.) | Transição (s) |
|:--|--:|--:|--:|
| Normal | 0,02 | 0,01 | 0 |
| Pré-desastre | 0,20 | 0,06 | 180 |
| Desastre | 8,00 | 0,20 | 30 |
| Pós-desastre | 0,50 | 0,04 | 120 |

P.p. significa pontos percentuais da carga. A carga inicial é configurada apenas no `DeviceConfig`; os eventos modificam as taxas de consumo, mas não definem `battery_charge`.

| Alvo | Perfil 1: peso; intervalo (s) | Perfil 2: peso; intervalo (s) | Média teórica do atraso (ms) |
|:--|:--|:--|--:|
| Normal | 90%; 0,02–0,12 | 10%; 0,12–0,50 | 94,0 |
| Pré-desastre | 80%; 0,10–0,60 | 20%; 0,60–1,50 | 490,0 |
| Desastre | 75%; 0,80–1,80 | 25%; 2,00–4,00 | 1725,0 |
| Pós-desastre | 70%; 0,15–0,60 | 30%; 0,60–1,40 | 562,5 |

Em cada resposta, o simulador escolhe um perfil pelos pesos e sorteia um atraso uniforme dentro dele. A média é calculada por soma(peso / 100 × (min + max) / 2) e descreve apenas o atraso artificial configurado, não uma latência medida.

### 5.3 Cronograma

O tempo t = 0 é o início do coordenador de eventos (`ev-man`), depois que dispositivos e gateways estão prontos. Os `time_ms` do agendamento são relativos a esse instante. Os intervalos são fechados no início e abertos no fim.

| Intervalo (s) | Fase global | Ação principal |
|:--|:--|:--|
| [0, 300) | `normal` | Referência sem eventos |
| [300, 480) | `pre_disaster` | Transição de entrada em 8 nós |
| [480, 600) | `pre_disaster` | Permanência no alvo |
| [600, 630) | `disaster` | Transição crítica em 8 nós |
| [630, 690) | `disaster` | Degradação estabelecida |
| [690, 750) | `disaster` | Falha transitória de rede e início do esgotamento |
| [750, 900) | `disaster` | Rede de `*-0002` retorna ao perfil crítico; `*-0001` sem energia |
| [900, 1020) | `post_disaster` | Recuperação gradual em 6 nós |
| [1020, 1200) | `post_disaster` | Recuperação parcial estabelecida |

O agendamento completo (`schedule.json`) contém 26 POSTs: 8 de pré-desastre, 8 de desastre, 4 de falhas especiais e 6 de recuperação. Os instantes são planejados; o recebimento CoAP e o temporizador energético introduzem pequenas diferenças. Uma execução só é considerada consistente depois de confirmar a aceitação dos eventos e observar os comportamentos previstos. O coordenador termina após enviar os eventos de 900 s, mas a coleta deve continuar até 1200 s.

As duas falhas ocorrem aos 690 s, com transição zero: `*-0001` recebe descarga em repouso de 120 p.p./min e se esgota em até cerca de 60 s, e `*-0002` perde 100% das consultas por 60 s e volta ao perfil de desastre. Na recuperação, a descarga desacelera, sem recompor a carga perdida, e os dois sensores esgotados não recebem evento. Na transição, os perfis de atraso mudam de uma vez, na metade (aos 390 s no pré-desastre).

## 6. Rotulagem

O alvo principal identifica a **fase global do ambiente** em cada execução dos cenários `thermal-event-v1`, `thermal-event-v2` e `thermal-event-v3`. Os rótulos vêm do roteiro de eventos confirmado, não de limiares aplicados às temperaturas, baterias ou erros. Isso permite avaliar se as observações disponíveis explicam a fase sem usar uma regra que já defina a resposta.

### 6.1 Regras temporais

O rótulo é a fase em vigor no instante em que o gateway enviou a consulta. A tabela de fases de cada execução está em `configuracoes/run-XX/phases.csv`. A da v1 é:

| Tempo de envio (s) | `label` | Interpretação |
|:--|:--|:--|
| `0 <= t < 300` | `normal` | Referência anterior ao incidente |
| `300 <= t < 600` | `pre_disaster` | Entrada gradual e permanência em degradação inicial |
| `600 <= t < 900` | `disaster` | Período crítico, incluindo falhas |
| `900 <= t < 1200` | `post_disaster` | Recuperação parcial |

Na v2 e na v3 mudam os limites e, na v3, também as fases presentes e a ordem delas.

O tempo é contado a partir de `t0`, o instante em que o coordenador de eventos começa:

```text
elapsed_s = (sent_time - t0_ns) / 1_000_000_000
```

O `ev-man` não registra esse instante. Por isso, a coleta grava `t0_ns`, o relógio do sistema em nanossegundos, imediatamente antes de iniciá-lo, e a organização o compara com o horário em que os sensores registraram os eventos. Todos os programas rodam na mesma máquina e usam o mesmo relógio; em uma coleta distribuída, também seria preciso sincronizá-los.

Dois campos do simulador não servem para rotular: o `timestamp` da resposta, porque o gateway repete o anterior em uma falha, e o `event_type`, que descreve o mecanismo do evento (`transient` ou `permanent`), e não a fase.

### 6.2 Exemplos de fronteira

Com os limites da v1. Cada fase inclui o instante em que começa e exclui o instante em que termina:

| `elapsed_s` | `label` | `in_transition` |
|--:|:--|--:|
| 0 | `normal` | 0 |
| 299,999 | `normal` | 0 |
| 300 | `pre_disaster` | 1 |
| 479,999 | `pre_disaster` | 1 |
| 480 | `pre_disaster` | 0 |
| 600 | `disaster` | 1 |
| 630 | `disaster` | 0 |
| 900 | `post_disaster` | 1 |
| 1020 | `post_disaster` | 0 |
| 1200 | Fora do roteiro: a linha não entra no dataset | — |

- **`in_transition`** marca a transição da fase global. Os controles recebem a mesma marca, embora os parâmetros deles não mudem.
- **`crossed_phase`** marca a resposta que chegou em outra fase ou depois do fim do roteiro. Essas consultas ficam no dataset, mas fora do treino e do teste. Elas entram nas janelas das consultas seguintes, porque um gateway real as teria recebido.

### 6.3 Fase global, dispositivo e disponibilidade

O rótulo é do ambiente, e não do sensor. Um controle pode medir 24 °C, com bateria alta, durante o desastre: o rótulo dele é `disaster`, e a coluna `device_role` explica a situação na auditoria. Por isso, uma leitura isolada nem sempre basta para reconhecer a fase, e os modelos usam também o histórico recente e os outros sensores do gateway (janelas).

`available` não depende da fase: vale 1 quando a consulta teve uma resposta válida e 0 quando não teve. Falha energética e falha de rede não criam outro rótulo.

### 6.4 Confirmação do roteiro

O rótulo só é confiável se o roteiro aconteceu como planejado. A organização confere isso em cada execução (seção 7.4): origem do tempo, aceitação e horário dos eventos, efeito das falhas e coleta até o fim da última fase. Uma execução reprovada é coletada de novo e não entra no dataset.

O `run_id` identifica uma coleta: reúne o nome da execução e o `t0_ns`, e muda se ela for refeita.

Casos particulares:

- **Execução sem desastre (v2 e v3).** Todas as consultas são `normal`, inclusive durante as perturbações benignas.
- **Começo fora do normal (v3).** Os sensores afetados são ligados já no estado da primeira fase, sem evento de entrada. O rótulo vale desde `t = 0`, e a primeira fase não tem transição.
- **Volta ao normal sem desastre (v3).** O rótulo volta a ser `normal` quando o sensor começa a voltar aos valores originais. Essa volta faz parte do evento do pré-desastre, do tipo `transient`; por isso, o `event_name` continua `Pre-disaster` até ela terminar. As leituras só voltam à faixa original ao fim da transição, marcada em `in_transition`.

### 6.5 Atributos e prevenção de vazamento

Os modelos recebem só o que um gateway real teria no momento da decisão. Os conjuntos comparados são:

| Conjunto | Colunas |
|:--|:--|
| Sensores | `temperature`, `pressure` |
| Rede | `latency_ms`, `available`, `drop_rate` |
| Bateria | `battery_rate_pp_min`; nos notebooks 01 a 03, também `battery` |
| Janelas | Resumos das colunas acima, por sensor e por gateway (`modelos/janelas.py`) |

A taxa de descarga (`battery_rate_pp_min`) é preferível ao nível da bateria: mede o consumo recente, que depende da fase, sem depender da carga inicial.

Ficam de fora:

| O quê | Por quê |
|:--|:--|
| `label`, `event_name`, `event_type`, `in_transition`, `crossed_phase` e a composição da execução | Revelam o roteiro |
| `elapsed_s`, `timestamp`, `sent_time`, `receipt_time` e `message_id` | Indicam a posição no roteiro |
| `run_id`, `scenario_id`, `device_id` e `gateway_id` | Identificam a origem da linha |
| `device_role`, `latitude` e `longitude` | Os sensores afetados são escolhidos pela posição |
| `drop_percentage` e as taxas de descarga dos JSONs | São parâmetros da simulação, e não medições |

A função `prever_rodadas`, em `modelos/comum.py`, que faz os treinos e as previsões dos notebooks 04 a 06 e do `avaliar_dataset.py`, para se receber uma coluna que não seja observável (`conferir_atributos`).

Treino e teste são separados por execuções inteiras; a divisão aleatória de linhas aparece nos notebooks 02 e 03 só para comparação. A imputação e a padronização são ajustadas só no treino. A v1 tem uma única execução e, por isso, é avaliada entre gateways; ela serviu para verificar a geração dos dados, e não a generalização.

### 6.6 Detecção, e não antecipação

Os modelos reconhecem a fase atual. Antecipar um desastre é outra tarefa, que este trabalho não avalia. O dataset permite estudá-la com outro alvo, e há duas formas diferentes de defini-lo, com um horizonte de 60 s:

- **estado futuro:** 1 quando `label(t + 60)` é `disaster`. Inclui consultas feitas já durante o desastre;
- **início do desastre:** 1 quando o desastre começa em `(t, t + 60]`, só com consultas anteriores a ele.

Só a segunda mede um alerta antecipado. Nas duas, as janelas continuam limitadas ao que é conhecido até `t`, e as consultas cujo alvo fica depois do fim da execução são retiradas.

## 7. Coleta e organização

### 7.1 Coleta

Para cada execução, `coletar_dados.py` abre os mesmos comandos do manual do simulador, cada um no lugar de um terminal: sensores em lote (`iot-sim-batch`), um `iot-gw` por gateway e o `ev-man`. Ele espera o aquecimento (60 s na v1 e na v2, 120 s na v3 e na v3_ineditas), registra t0 e envia Ctrl+C a cada programa 20 s depois do fim da última fase. Cada execução usa portas próprias, então várias rodam ao mesmo tempo. As já coletadas são puladas, o que permite retomar uma coleta interrompida. Se a configuração de uma execução mudou depois da coleta, o script para e avisa, porque as fases seriam rotuladas errado.

No fim de cada versão, a etapa `coleta` confere todas as execuções (seção 7.4). As que falharam ou foram reprovadas são coletadas mais uma vez, com a mesma configuração. As reprovadas não são apagadas: ficam em `coleta/reprovadas/`, fora do dataset. A conferência só verifica se a coleta seguiu o roteiro; nenhum resultado de modelo participa dela.

O intervalo entre consultas e o aquecimento vêm do `summary.json` das configurações (`request_interval_ms` e `warmup_s`). Cada execução da v3 leva de 7 a 21 minutos.

Cada pasta de coleta (`dataset/v*/coleta/run-XX/`) contém:

| Arquivo | Gerado por | Conteúdo |
|:--|:--|:--|
| `logs/gw-*.csv` | `iot-gw` (um por gateway) | Cada consulta: tempos de envio e recebimento, medições e código de erro. |
| `configuracao_sha256.txt` | `coletar_dados.py` | Resumo da configuração usada, para reconhecer uma coleta feita com outro cenário. |
| `t0_ns.txt` | `coletar_dados.py` | Instante Unix, em nanossegundos, imediatamente antes de iniciar o `ev-man`: a origem da rotulagem. |
| `evman.log` | `ev-man` | Resposta a cada evento enviado (`2.01 Created`). |
| `batch.log` | `iot-sim-batch` | Horário em que cada sensor recebeu um evento e esgotamentos de bateria. |
| `gw-001.log`, `gw-002.log` | `iot-gw` | Tipo de cada falha (timeout ou `5.03`), sem horário. |

### 7.2 Mapa ao vivo do simulador

O simulador tem uma página que mostra os sensores e as leituras ao vivo: `iot-sim-main/web/index.html`. Os gateways publicam em `/gw/run-XX-001/` e `/gw/run-XX-002/`, que o tópico padrão da página (`/gw/+/`) já recebe. Para usá-la, o Mosquitto precisa aceitar WebSocket na porta 9001, com estas linhas na configuração dele:

```text
listener 1883 127.0.0.1
listener 9001 127.0.0.1
protocol websockets
allow_anonymous true
```

### 7.3 Restrições do simulador

Pontos que exigem atenção ao executar e organizar os dados:

1. **Unidades:** `delay_profiles.min/max` estão em segundos; `time_ms` e o intervalo do gateway, em milissegundos. `drop_percentage` usa a escala 0–100. A descarga em repouso é em p.p. por minuto; o custo de transmissão, em p.p. por operação processada.
2. **Perda e consulta:** o descarte simulado espera 20 s, e o gateway tem timeout de 15 s. Retransmissões CoAP e timeouts fazem a taxa de consultas malsucedidas diferir da probabilidade de descarte configurada.
3. **Frequência efetiva:** os 5000 ms são um intervalo solicitado. O gateway espera a resposta ou o timeout de cada dispositivo antes de seguir; não há garantia de uma linha por nó a cada 5 s durante a degradação.
4. **CSV e ausências:** o gateway usa `;` como delimitador. Após uma resposta prévia, erros são gravados com `error > 0`, `receipt_time = -1` e sensores e bateria em zero; esses zeros não são medições. Antes da primeira resposta bem-sucedida, uma tentativa com erro não gera linha, mas o `message_id` sequencial permite detectar essa perda. O CSV não distingue timeout de `5.03`; essa distinção aparece apenas na saída do gateway.
5. **Origem temporal:** o `ev-man` não grava um `t0_ns`. A coleta o registra imediatamente antes de iniciar o coordenador e guarda a saída do `ev-man` com a aceitação dos POSTs.
6. **Dois gateways:** os CSVs usam o horário com resolução de segundos no nome. Os gateways devem ser iniciados com pelo menos 2 s de separação para não escreverem no mesmo arquivo.
7. **Carga e sementes:** não há campo de semente aleatória nem de recarga nos JSONs. Usar os mesmos JSONs não torna leituras e perdas idênticas entre execuções.

### 7.4 Organização e conferência

O `dataset/organizar_dados.py` usa apenas a biblioteca padrão do Python. Para cada execução:

1. **Une os CSVs dos gateways** e identifica sensor, gateway e papel pelas configurações da execução.
2. **Trata as limitações do CSV do gateway.** Em uma falha, o gateway grava temperatura, pressão e bateria iguais a zero e repete o horário da última resposta; esses valores viram ausências. A latência é `receipt_time - sent_time`, apenas para respostas válidas.
3. **Atribui o rótulo** pelo tempo de envio relativo a `t0` e pela tabela de fases da execução (seção 6). Marca `in_transition` e `crossed_phase` e separa as consultas anteriores a `t0` e posteriores à última fase.
4. **Calcula atributos de janela observáveis:**
   - `drop_rate`: fração de falhas nas últimas 12 tentativas do sensor;
   - `battery_rate_pp_min`: descarga desde a leitura válida feita pelo menos 60 s antes.
5. **Confere a execução** e grava o resultado no `execucao.json`, com a origem do tempo, os eventos confirmados, as contagens e os hashes dos arquivos usados.

Uma execução só é aceita com `status = completed`, quando todas as conferências de `checks` são verdadeiras:

| Nome em `checks` | O que confere | Causa provável de uma falha |
|:--|:--|:--|
| `events_accepted_2_01` | Cada evento foi enviado uma vez e aceito com `2.01 Created` | Sensor desligado ou sem bateria na hora do evento; ver `evman.log` |
| `events_logged_by_devices` | Os sensores registraram todos os eventos enviados | A mesma; ver `batch.log` |
| `events_received_within_1s` | Cada evento foi recebido a menos de 1 s da hora marcada | Computador sobrecarregado |
| `collection_covers_full_cycle` | Há consultas nos primeiros 5 s e depois do fim da última fase | Coleta interrompida ou computador suspenso |
| `expected_classes` | As fases do `phases.csv` aparecem no dataset, e só elas | A mesma |
| `all_devices` | Todos os sensores têm consultas gravadas | Um sensor não ligou ou nunca respondeu; ver `batch.log` |
| `no_attempt_lost_in_cycle` | O gateway não deixou de gravar nenhuma tentativa dentro do roteiro (explicado abaixo) | Timeouts seguidos no aquecimento |
| `energy_failure_is_permanent` | O sensor sem energia para de responder em até 70 s e não volta | O evento de falha não fez efeito |
| `network_failure_is_transient` | O sensor não responde durante a falha de rede e volta depois | Desastre curto demais para a volta, em um cenário próprio |
| `controls_stay_normal` | Os controles ficam na faixa normal de temperatura, fora dos aquecimentos benignos, e respondem a pelo menos 85% das consultas | Perdas altas no estado normal, em um cenário próprio |
| `readable_records` | Só aparece quando os registros estão incompletos ou corrompidos; o motivo fica em `check_details.error` | Disco cheio ou coleta encerrada à força |

Uma falha reprova só aquela execução. A etapa `coleta` a separa e a refaz uma vez, sem intervenção. Se ela for reprovada de novo pelo mesmo motivo, veja os registros em `coleta/reprovadas/`. Se a causa for o computador, feche outros programas antes de repetir o comando; na etapa `dataset`, `--batch-size` reduz as execuções simultâneas.

Uma observação sobre os registros:

- **Tentativas iniciais não gravadas.** O `iot-gw` só começa a gravar um sensor no CSV depois da primeira resposta válida; uma falha anterior não gera linha. Como o estado normal tem 1% de perda, cada sensor tem 1% de chance de perder a primeira consulta — com 83 sensores na v2, cerca de um caso por coleta.
  - *Como é detectado.* O gateway numera todas as tentativas (`message_id`), inclusive as não gravadas, e imprime cada falha, na ordem, em `gw-001.log`/`gw-002.log`. Se a primeira linha de um sensor tem `message_id` m, o script confere na saída do gateway que as m − 1 falhas anteriores foram timeouts. Cada timeout ocupa 15 s, então a última tentativa perdida foi enviada pelo menos 15 s antes da primeira linha gravada. A verificação só aprova a execução se essas tentativas ficaram antes de `t0`.
  - *O que aconteceu na v2.* Duas tentativas não foram gravadas: `device-01-0001` na execução 04 e `device-02-0004` na execução 08. As duas foram timeouts enviados 13,8 s e 9,2 s antes de `t0`, fora do ciclo; o dataset não perdeu nenhuma tentativa. Os detalhes estão em `check_details.initial_attempts_not_logged` de `v2/execucao.json`.
  - *O que aconteceu na v3.* Quarenta e quatro tentativas de 37 sensores não foram gravadas, todas timeouts ocorridos mais de 100 s antes de `t0`. O dataset não perdeu nenhuma tentativa.
  - *Como evitar.* A coleta da v2 esperou 17 s entre os gateways e o `ev-man`; a coleta atual espera pelo menos 60 s: para uma tentativa ser perdida dentro do ciclo, seriam necessários pelo menos quatro timeouts seguidos no mesmo sensor (chance da ordem de 1 em 100 milhões).

## Anexo: execuções da versão 3

| Exec. | Composição | Fases e durações (s) | Sensores | Int. | Evolução | Contr. | Degr. | Energia | Rede | Benig. |
|:--|:--|:--|:--|--:|:--|--:|--:|--:|--:|--:|
| 01 | `normal` | N 720 | 5 + 4 | — | — | 9 | 0 | 0 | 0 | 0 |
| 02 | `normal_disaster` | N 300 → D 240 | 4 + 5 | 1,00 | D brusca | 5 | 2 | 0 | 2 | 1 |
| 03 | `alert_without_disaster` | N 360 → Pré 300 → N 300 | 4 + 6 | 0,78 | Pré rápida | 2 | 8 | 0 | 0 | 3 |
| 04 | `without_recovery` | N 300 → Pré 210 → D 270 | 5 + 6 | 1,09 | Pré gradual; D brusca | 5 | 4 | 1 | 1 | 1 |
| 05 | `sudden_with_recovery` | N 270 → D 330 → Pós 270 | 6 + 5 | 1,23 | D progressiva; Pós livre | 6 | 2 | 1 | 2 | 2 |
| 06 | `full_cycle` | N 330 → Pré 300 → D 240 → Pós 360 | 6 + 4 | 0,79 | Pré lenta; D progressiva; Pós lenta | 3 | 3 | 2 | 2 | 1 |
| 07 | `start_in_pre_disaster` | Pré 300 → D 270 | 4 + 6 | 1,24 | Pré desenvolvido; D brusca | 6 | 2 | 1 | 1 | 0 |
| 08 | `start_in_disaster` | D 240 → Pós 330 | 5 + 4 | 1,19 | D desenvolvido; Pós rápida | 2 | 5 | 1 | 1 | 0 |
| 09 | `normal` | N 840 | 6 + 6 | — | — | 12 | 0 | 0 | 0 | 4 |
| 10 | `normal_disaster` | N 330 → D 300 | 4 + 4 | 1,15 | D progressiva | 3 | 4 | 1 | 0 | 0 |
| 11 | `alert_without_disaster` | N 360 → Pré 240 → N 360 | 5 + 4 | 0,99 | Pré lenta | 2 | 7 | 0 | 0 | 1 |
| 12 | `without_recovery` | N 360 → Pré 240 → D 240 | 4 + 6 | 0,99 | Pré rápida; D progressiva | 4 | 4 | 0 | 2 | 0 |
| 13 | `sudden_with_recovery` | N 330 → D 300 → Pós 240 | 6 + 5 | 0,81 | D brusca; Pós livre | 5 | 4 | 1 | 1 | 0 |
| 14 | `full_cycle` | N 300 → Pré 330 → D 300 → Pós 270 | 5 + 4 | 1,17 | Pré gradual; D brusca; Pós rápida | 5 | 3 | 1 | 0 | 3 |
| 15 | `start_in_pre_disaster` | Pré 330 → D 270 | 6 + 4 | 0,89 | Pré desenvolvido; D progressiva | 3 | 5 | 1 | 1 | 0 |
| 16 | `start_in_disaster` | D 240 → Pós 270 | 6 + 5 | 1,04 | D desenvolvido; Pós lenta | 5 | 5 | 0 | 1 | 0 |
| 17 | `normal` | N 600 | 5 + 6 | — | — | 11 | 0 | 0 | 0 | 3 |
| 18 | `normal_disaster` | N 330 → D 330 | 6 + 6 | 0,82 | D brusca | 5 | 6 | 0 | 1 | 1 |
| 19 | `alert_without_disaster` | N 300 → Pré 210 → N 360 | 4 + 4 | 0,79 | Pré gradual | 3 | 5 | 0 | 0 | 2 |
| 20 | `without_recovery` | N 270 → Pré 210 → D 300 | 5 + 4 | 0,76 | Pré lenta; D brusca | 3 | 3 | 1 | 2 | 1 |
| 21 | `sudden_with_recovery` | N 330 → D 360 → Pós 270 | 6 + 4 | 0,90 | D progressiva; Pós rápida | 5 | 3 | 1 | 1 | 2 |
| 22 | `full_cycle` | N 360 → Pré 300 → D 330 → Pós 360 | 4 + 6 | 1,29 | Pré rápida; D progressiva; Pós lenta | 5 | 3 | 1 | 1 | 2 |
| 23 | `start_in_pre_disaster` | Pré 270 → D 360 | 6 + 5 | 1,04 | Pré desenvolvido; D brusca | 3 | 5 | 1 | 2 | 0 |
| 24 | `start_in_disaster` | D 270 → Pós 270 | 5 + 6 | 1,17 | D desenvolvido; Pós livre | 3 | 7 | 1 | 0 | 0 |
| 25 | `normal` | N 720 | 4 + 5 | — | — | 9 | 0 | 0 | 0 | 0 |
| 26 | `normal_disaster` | N 330 → D 240 | 5 + 6 | 0,98 | D brusca | 6 | 4 | 1 | 0 | 2 |
| 27 | `alert_without_disaster` | N 360 → Pré 210 → N 300 | 4 + 5 | 1,11 | Pré rápida | 4 | 5 | 0 | 0 | 1 |
| 28 | `without_recovery` | N 240 → Pré 270 → D 270 | 6 + 4 | 0,72 | Pré gradual; D progressiva | 4 | 4 | 0 | 2 | 1 |
| 29 | `sudden_with_recovery` | N 300 → D 300 → Pós 360 | 6 + 6 | 0,98 | D brusca; Pós lenta | 3 | 7 | 1 | 1 | 3 |
| 30 | `full_cycle` | N 240 → Pré 270 → D 270 → Pós 270 | 5 + 5 | 0,90 | Pré lenta; D progressiva; Pós rápida | 4 | 3 | 1 | 2 | 3 |
| 31 | `start_in_pre_disaster` | Pré 270 → D 360 | 5 + 4 | 1,11 | Pré desenvolvido; D progressiva | 3 | 4 | 2 | 0 | 0 |
| 32 | `start_in_disaster` | D 330 → Pós 240 | 4 + 6 | 0,82 | D desenvolvido; Pós livre | 2 | 6 | 1 | 1 | 0 |
| 33 | `normal` | N 750 | 5 + 6 | — | — | 11 | 0 | 0 | 0 | 3 |
| 34 | `normal_disaster` | N 270 → D 300 | 6 + 5 | 1,26 | D progressiva | 6 | 4 | 0 | 1 | 1 |
| 35 | `alert_without_disaster` | N 240 → Pré 270 → N 300 | 6 + 5 | 0,80 | Pré lenta | 5 | 6 | 0 | 0 | 3 |
| 36 | `without_recovery` | N 360 → Pré 330 → D 240 | 5 + 5 | 1,27 | Pré rápida; D brusca | 4 | 2 | 2 | 2 | 3 |
| 37 | `sudden_with_recovery` | N 270 → D 240 → Pós 240 | 6 + 6 | 1,10 | D progressiva; Pós rápida | 6 | 4 | 1 | 1 | 2 |
| 38 | `full_cycle` | N 270 → Pré 300 → D 330 → Pós 240 | 4 + 4 | 1,03 | Pré gradual; D brusca; Pós lenta | 4 | 0 | 2 | 2 | 1 |
| 39 | `start_in_pre_disaster` | Pré 210 → D 240 | 5 + 5 | 0,89 | Pré desenvolvido; D brusca | 4 | 5 | 0 | 1 | 0 |
| 40 | `start_in_disaster` | D 270 → Pós 360 | 5 + 6 | 0,91 | D desenvolvido; Pós livre | 4 | 6 | 1 | 0 | 0 |
| 41 | `normal` | N 810 | 5 + 4 | — | — | 9 | 0 | 0 | 0 | 5 |
| 42 | `normal_disaster` | N 270 → D 330 | 5 + 4 | 0,85 | D progressiva | 4 | 1 | 2 | 2 | 1 |
| 43 | `alert_without_disaster` | N 360 → Pré 210 → N 240 | 4 + 5 | 1,22 | Pré gradual | 4 | 5 | 0 | 0 | 2 |
| 44 | `without_recovery` | N 300 → Pré 330 → D 360 | 6 + 4 | 1,00 | Pré lenta; D progressiva | 5 | 2 | 2 | 1 | 3 |
| 45 | `sudden_with_recovery` | N 270 → D 270 → Pós 360 | 5 + 4 | 0,93 | D brusca; Pós livre | 4 | 3 | 1 | 1 | 1 |
| 46 | `full_cycle` | N 270 → Pré 240 → D 270 → Pós 330 | 4 + 5 | 0,79 | Pré rápida; D brusca; Pós rápida | 4 | 4 | 1 | 0 | 2 |
| 47 | `start_in_pre_disaster` | Pré 270 → D 300 | 4 + 4 | 1,25 | Pré desenvolvido; D brusca | 2 | 4 | 1 | 1 | 0 |
| 48 | `start_in_disaster` | D 270 → Pós 240 | 6 + 5 | 1,21 | D desenvolvido; Pós lenta | 6 | 2 | 2 | 1 | 0 |
| 49 | `normal` | N 840 | 6 + 5 | — | — | 11 | 0 | 0 | 0 | 4 |
| 50 | `normal_disaster` | N 300 → D 360 | 4 + 4 | 1,14 | D brusca | 4 | 3 | 0 | 1 | 2 |
| 51 | `alert_without_disaster` | N 300 → Pré 300 → N 270 | 6 + 4 | 1,10 | Pré rápida | 4 | 6 | 0 | 0 | 2 |
| 52 | `without_recovery` | N 330 → Pré 210 → D 330 | 6 + 6 | 1,30 | Pré lenta; D brusca | 6 | 5 | 1 | 0 | 0 |
| 53 | `sudden_with_recovery` | N 270 → D 240 → Pós 270 | 6 + 6 | 0,81 | D progressiva; Pós lenta | 7 | 2 | 1 | 2 | 3 |
| 54 | `full_cycle` | N 270 → Pré 270 → D 330 → Pós 270 | 6 + 5 | 0,71 | Pré gradual; D progressiva; Pós livre | 4 | 3 | 2 | 2 | 3 |
| 55 | `start_in_pre_disaster` | Pré 240 → D 330 | 6 + 5 | 0,98 | Pré desenvolvido; D progressiva | 4 | 6 | 0 | 1 | 0 |
| 56 | `start_in_disaster` | D 240 → Pós 270 | 6 + 6 | 0,80 | D desenvolvido; Pós rápida | 6 | 5 | 1 | 0 | 0 |
| 57 | `normal` | N 630 | 5 + 5 | — | — | 10 | 0 | 0 | 0 | 3 |
| 58 | `normal_disaster` | N 360 → D 270 | 4 + 5 | 1,08 | D progressiva | 3 | 2 | 2 | 2 | 3 |
| 59 | `alert_without_disaster` | N 330 → Pré 270 → N 330 | 4 + 6 | 1,03 | Pré gradual | 3 | 7 | 0 | 0 | 1 |
| 60 | `without_recovery` | N 330 → Pré 300 → D 300 | 4 + 4 | 0,72 | Pré rápida; D progressiva | 3 | 3 | 1 | 1 | 2 |
| 61 | `sudden_with_recovery` | N 360 → D 360 → Pós 360 | 6 + 4 | 1,20 | D brusca; Pós lenta | 3 | 5 | 1 | 1 | 0 |
| 62 | `full_cycle` | N 330 → Pré 300 → D 300 → Pós 300 | 6 + 5 | 1,14 | Pré lenta; D brusca; Pós livre | 5 | 4 | 1 | 1 | 2 |
| 63 | `start_in_pre_disaster` | Pré 300 → D 330 | 5 + 4 | 0,85 | Pré desenvolvido; D brusca | 4 | 3 | 1 | 1 | 0 |
| 64 | `start_in_disaster` | D 240 → Pós 240 | 6 + 5 | 1,06 | D desenvolvido; Pós rápida | 3 | 6 | 1 | 1 | 0 |
| 65 | `normal` | N 750 | 4 + 5 | — | — | 9 | 0 | 0 | 0 | 5 |
| 66 | `normal_disaster` | N 360 → D 330 | 5 + 6 | 0,71 | D brusca | 6 | 1 | 2 | 2 | 2 |
| 67 | `alert_without_disaster` | N 360 → Pré 300 → N 330 | 5 + 5 | 1,16 | Pré lenta | 5 | 5 | 0 | 0 | 2 |
| 68 | `without_recovery` | N 300 → Pré 210 → D 300 | 6 + 6 | 1,27 | Pré gradual; D progressiva | 2 | 8 | 1 | 1 | 3 |
| 69 | `sudden_with_recovery` | N 240 → D 330 → Pós 240 | 6 + 5 | 0,87 | D brusca; Pós rápida | 5 | 2 | 2 | 2 | 1 |
| 70 | `full_cycle` | N 300 → Pré 210 → D 360 → Pós 360 | 6 + 5 | 0,96 | Pré rápida; D progressiva; Pós livre | 4 | 5 | 0 | 2 | 1 |
| 71 | `start_in_pre_disaster` | Pré 300 → D 300 | 6 + 5 | 0,93 | Pré desenvolvido; D progressiva | 6 | 4 | 0 | 1 | 0 |
| 72 | `start_in_disaster` | D 330 → Pós 330 | 6 + 5 | 0,73 | D desenvolvido; Pós lenta | 7 | 2 | 2 | 0 | 0 |

N: normal; D: desastre. Sensores: gw-001 + gw-002. Int.: intensidade. Contr., Degr., Energia e Rede: quantidade de sensores de controle, com degradação, com falha energética e com falha de rede. Benig.: perturbações benignas. As transições, os epicentros e as sementes estão em `configuracoes/summary.json`.
