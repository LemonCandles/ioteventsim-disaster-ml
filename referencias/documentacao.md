# Documentação do projeto

Todas as explicações do trabalho em um só lugar: os cenários, a rotulagem, a coleta, o dataset, os modelos e os resultados. Os comandos para executar cada etapa estão no [README](../README.md).

- [1. Visão geral](#1-visão-geral)
  - [1.1 Quem faz cada etapa](#11-quem-faz-cada-etapa)
  - [1.2 As três versões](#12-as-três-versões)
  - [1.3 O que dá para reproduzir](#13-o-que-dá-para-reproduzir)
  - [1.4 Nomes, código e testes](#14-nomes-código-e-testes)
- [2. Cenários](#2-cenários)
  - [2.1 Fenômeno e limites da representação](#21-fenômeno-e-limites-da-representação)
  - [2.2 As quatro fases e o sorteio das leituras](#22-as-quatro-fases-e-o-sorteio-das-leituras)
  - [2.3 Valores de cada fase](#23-valores-de-cada-fase)
  - [2.4 Sensores afetados e falhas](#24-sensores-afetados-e-falhas)
  - [2.5 De onde saíram esses valores](#25-de-onde-saíram-esses-valores)
  - [2.6 Arquivos dos cenários](#26-arquivos-dos-cenários)
  - [2.7 Criar o seu próprio cenário](#27-criar-o-seu-próprio-cenário)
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
- [8. Dataset](#8-dataset)
  - [8.1 Comparação entre as versões](#81-comparação-entre-as-versões)
  - [8.2 O que o simulador grava](#82-o-que-o-simulador-grava)
  - [8.3 Como cada campo foi adaptado](#83-como-cada-campo-foi-adaptado)
  - [8.4 Dicionário das colunas](#84-dicionário-das-colunas)
  - [8.5 Valores ausentes e zeros](#85-valores-ausentes-e-zeros)
  - [8.6 Importação para análise](#86-importação-para-análise)
  - [8.7 Valores configurados e observados](#87-valores-configurados-e-observados)
- [9. Modelos e resultados](#9-modelos-e-resultados)
  - [9.1 Notebooks e módulos](#91-notebooks-e-módulos)
  - [9.2 Figuras e tabelas](#92-figuras-e-tabelas)
  - [9.3 Incerteza, transições e tempo de detecção (notebooks 04 a 06)](#93-incerteza-transições-e-tempo-de-detecção-notebooks-04-a-06)
  - [9.4 Versão 1 (notebooks 01 e 02)](#94-versão-1-notebooks-01-e-02)
  - [9.5 Versão 2 e comparação (notebook 03)](#95-versão-2-e-comparação-notebook-03)
  - [9.6 Comparação de modelos (notebook 04)](#96-comparação-de-modelos-notebook-04)
  - [9.7 Composição dos estados (notebook 05)](#97-composição-dos-estados-notebook-05)
  - [9.8 Janelas temporais (notebook 06)](#98-janelas-temporais-notebook-06)
  - [9.9 Executar um notebook só](#99-executar-um-notebook-só)
  - [9.10 Avaliar um dataset próprio](#910-avaliar-um-dataset-próprio)
- [10. Limites](#10-limites)
- [11. Fontes](#11-fontes)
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

### 1.4 Nomes, código e testes

**Idioma.** Textos, comentários e nomes de pastas e arquivos do projeto ficam em português. Seguem o simulador, em inglês, os arquivos no formato dele (`cenarios/modelos/`, o `disaster-plan.json` e o conteúdo de cada `run-XX/`), as opções dos scripts e as chaves, as colunas e os valores dos cenários e do dataset. No código, os scripts que lidam com esses arquivos (`cenarios/`, `dataset/` e `reproduzir.py`) usam nomes em inglês, e os módulos e notebooks de `modelos/` e os testes, em português.

**Execução.** Cada etapa é um comando do `reproduzir.py`, que chama os demais scripts. Para chamar um deles diretamente, use `python3 -m` na raiz do repositório, de onde partem os imports: por exemplo, `python3 -m dataset.organizar_dados v3`.

**Testes.** `python3 reproduzir.py testes` confere o código em menos de um minuto, sem coletar nada:

| Arquivo em `testes/` | O que confere |
|:--|:--|
| `testar_cenarios.py` | A mesma semente produz as configurações versionadas da v2, da v3 e da v3_ineditas; os erros de escrita em um plano são explicados; os eventos combinam com o papel de cada sensor |
| `testar_verificacao.py` | Cada defeito em uma configuração é apontado antes da coleta. Usa os carregadores do simulador e é pulado se ele não estiver instalado |
| `testar_dataset_proprio.py` | Um cenário próprio é copiado, gerado e retomado sem misturar planos ou opções, e nunca se apaga o plano da pessoa |
| `testar_organizacao.py` | Rótulos nas fronteiras, ausências e cada conferência da seção 7.4, com uma coleta inventada e cópias dela com um defeito |
| `testar_coleta.py` | Os programas são ligados e encerrados na ordem certa; uma falha ou um Ctrl+C não perde as coletas prontas; só as execuções reprovadas ou com falha são refeitas, uma única vez, e as reprovadas ficam guardadas |
| `testar_modelos.py` | As janelas não usam informação futura; a posição de cada consulta na fase e a composição vêm da execução certa; os atributos proibidos são recusados; intervalos, atrasos, alarmes e regra de limiares batem com contas feitas de outro modo; um treino guardado é refeito se o código dele mudar |
| `testar_avaliar.py` | Avisos, divisões, medidas e saídas da avaliação de um dataset próprio |
| `coleta_falsa.py` | Não é um teste: escreve os registros de uma coleta que cumpriu o roteiro, usados pelos outros |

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

### 2.7 Criar o seu próprio cenário

Não é preciso alterar nenhum código nem os arquivos do projeto: tudo fica em uma pasta sua, que pode estar fora do repositório.

1. **Crie a pasta.** Ela recebe o plano da v3, com outra semente e três repetições, e uma cópia dos modelos.

   ```bash
   python3 reproduzir.py cenario ~/meu_cenario
   ```

2. **Edite os JSONs.** `disaster-plan.json` define as execuções; `modelos/` tem o sensor normal e os eventos, no formato do simulador. A tabela abaixo diz onde fica cada coisa.
3. **Gere o dataset**, com o broker MQTT ativo. O plano é conferido antes, e cada problema aparece com o nome do campo. Depois vêm o tempo previsto e a coleta, que pode ser interrompida e retomada com o mesmo comando.

   ```bash
   python3 reproduzir.py dataset ~/meu_cenario
   ```

4. **Avalie os modelos** no dataset gerado (seção 9.10).

   ```bash
   python3 reproduzir.py avaliar ~/meu_cenario
   ```

| Para mudar | Arquivo | Campo |
|:--|:--|:--|
| As sequências de fases | `disaster-plan.json` | `compositions`: um nome e a lista de fases, entre `normal`, `pre_disaster`, `disaster` e `post_disaster`, em qualquer ordem |
| Quantas execuções | `disaster-plan.json` | `repetitions`: execuções de cada composição |
| A duração das fases, em segundos | `disaster-plan.json` | `phase_duration_range_s`; `normal_only_duration_range_s` vale para execuções só com `normal` |
| A velocidade das mudanças | `disaster-plan.json` | `transitions`, em fração da fase ou em segundos; `default_transitions` diz qual usar |
| A intensidade | `disaster-plan.json` | `intensity.level_ranges`; 1 reproduz os valores dos eventos. `intensity.effect` diz quanto cada valor varia por unidade de intensidade |
| A intensidade e a evolução de cada repetição | `disaster-plan.json` | `planned_runs`, opcional: composições ou repetições fora dele usam a faixa `free` e `default_transitions` |
| Sensores e posições | `disaster-plan.json` | `topology`: um ou dois gateways, quantos sensores em cada um e quantos são afetados, no mínimo |
| Diferenças entre os sensores | `disaster-plan.json` | `device_variation`: carga inicial, temperatura normal e consumo |
| Falhas de energia e de rede | `disaster-plan.json` | `failures`: probabilidade, em %, e segundos desde o início do desastre |
| Perturbações sem desastre | `disaster-plan.json` | `benign_events`; `repetitions_without_benign_events` lista as repetições sem elas |
| Temperatura, perdas, atraso e bateria de uma fase | `modelos/event-*.json` | `temperature_range`, `drop_percentage`, `delay_profiles`, `battery_idle_discharge` e `battery_transmit_discharge` |
| O estado normal dos sensores | `modelos/device-model.json` | Os mesmos campos, mais `pressure_range`. A faixa de temperatura e a carga são sorteadas em `device_variation` |

**Exemplo: um desastre que volta depois da recuperação, mais quente que o da v3.** Em `disaster-plan.json`, troque as composições e esvazie `planned_runs`, que cita as antigas:

```json
"compositions": {
  "normal": ["normal"],
  "recurring_disaster": ["normal", "disaster", "post_disaster", "disaster"]
},
"planned_runs": {}
```

Em `modelos/event-disaster.json`, troque `temperature_range` para `[38.0, 58.0]`. Com três repetições, são seis execuções.

- **Uma pasta, um cenário.** Se o plano ou um modelo mudar depois de começada a coleta, a retomada é recusada, para não misturar execuções diferentes. Crie outra pasta a partir da primeira: `python3 reproduzir.py cenario ~/outro_cenario --plan ~/meu_cenario/disaster-plan.json`.
- **Quantas repetições.** Com poucas execuções, o resultado depende muito do que foi sorteado. Três repetições das oito composições da v3 (24 execuções) levam cerca de 1h10.
- **Conferir a instalação antes:** `python3 reproduzir.py dataset teste --test` (cerca de 8 min).
- **O que não muda por JSON:** as quatro fases, os quatro papéis dos sensores e as regras de rotulagem (seção 6).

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
| Há exemplos suficientes em cada classe? | Sim para uma primeira análise: 20% a 28% por classe (2.064 linhas). Mas todas vêm de um único ciclo. |
| Os rótulos fazem sentido? | Sim: as fases seguem o cronograma confirmado nos registros, e as falhas aparecem onde foram programadas. |
| O cenário é fácil ou artificial demais? | Artificial em três pontos: tempos fixos, papéis idênticos e fixos nos dois grupos, e sensor e rede sempre degradados juntos. |
| Os modelos aprendem algo relevante ou uma regra trivial? | Em boa parte, uma regra trivial: **só a bateria** dá F1 macro 0,71 (completo: 0,79). |
| É preciso variar os parâmetros? | Sim: com uma execução não há como medir generalização. |

**O efeito relógio.** Todos os sensores começam com carga entre 94% e 100%, e a carga só diminui. Em um ciclo de tempos fixos, o nível de bateria indica quanto tempo se passou e, portanto, a fase. Os sensores de controle, cujas leituras são normais o tempo todo, foram classificados corretamente em 65% das consultas do pré-desastre e 56% das do desastre — o que só a bateria explica. Esse atalho não existiria em uma rede real, em que cada sensor tem uma carga diferente.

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

A função `prever_rodadas`, em `modelos/comum.py`, que faz os treinos e as previsões dos notebooks 02 a 06 e do `avaliar_dataset.py`, para se receber uma coluna que não seja observável (`conferir_atributos`).

Treino e teste são separados por execuções inteiras; a divisão aleatória de linhas aparece nos notebooks 02 e 03 só para comparação. A imputação e a padronização são ajustadas só no treino. A v1 tem uma única execução e, por isso, é avaliada entre gateways; ela serviu para verificar a geração dos dados, e não a generalização.

### 6.6 Detecção, e não antecipação

Os modelos reconhecem a fase atual. Antecipar um desastre é outra tarefa, que este trabalho não avalia. O dataset permite estudá-la com outro alvo, e há duas formas diferentes de defini-lo, com um horizonte de 60 s:

- **estado futuro:** 1 quando `label(t + 60)` é `disaster`. Inclui consultas feitas já durante o desastre;
- **início do desastre:** 1 quando o desastre começa em `(t, t + 60]`, só com consultas anteriores a ele.

Só a segunda mede um alerta antecipado. Nas duas, as janelas continuam limitadas ao que é conhecido até `t`, e as consultas cujo alvo fica depois do fim da execução são retiradas.

## 7. Coleta e organização

### 7.1 Coleta

Para cada execução, `coletar_dados.py` abre os mesmos comandos do manual do simulador, cada um no lugar de um terminal: sensores em lote (`iot-sim-batch`), um `iot-gw` por gateway e o `ev-man`. Ele espera o aquecimento (60 s na v1 e na v2, 120 s na v3 e na v3_ineditas), registra t0 e envia Ctrl+C a cada programa 20 s depois do fim da última fase. Cada execução usa portas próprias, então várias rodam ao mesmo tempo. As já coletadas são puladas, o que permite retomar uma coleta interrompida. Se a configuração de uma execução, o intervalo entre consultas ou o aquecimento mudaram depois da coleta, o script para e avisa: as fases seriam rotuladas errado, ou a mesma versão misturaria coletas com tempos diferentes.

No fim de cada versão, a etapa `coleta` confere todas as execuções (seção 7.4). As que falharam ou foram reprovadas são coletadas mais uma vez, com a mesma configuração. As reprovadas não são apagadas: ficam em `coleta/reprovadas/`, fora do dataset. A conferência só verifica se a coleta seguiu o roteiro; nenhum resultado de modelo participa dela.

O intervalo entre consultas e o aquecimento vêm do `summary.json` das configurações (`request_interval_ms` e `warmup_s`). Cada execução da v3 leva de 10 a 25 minutos, contando o aquecimento.

Cada pasta de coleta (`dataset/v*/coleta/run-XX/`) contém:

| Arquivo | Gerado por | Conteúdo |
|:--|:--|:--|
| `logs/gw-*.csv` | `iot-gw` (um por gateway) | Cada consulta: tempos de envio e recebimento, medições e código de erro. |
| `configuracao_sha256.txt` | `coletar_dados.py` | Resumo da configuração usada, do intervalo entre consultas e do aquecimento, para reconhecer uma coleta feita com outro cenário ou outros tempos. |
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
  - *O que aconteceu na v2.* Uma tentativa não foi gravada: `device-01-0002` na execução 06. Foi um timeout enviado 63 s antes de `t0`, fora do ciclo; o dataset não perdeu nenhuma tentativa. Os detalhes estão em `check_details.initial_attempts_not_logged` de `v2/execucao.json`.
  - *O que aconteceu na v3.* Quarenta e duas tentativas de 33 sensores não foram gravadas, todas timeouts ocorridos mais de 100 s antes de `t0`. Na v3_ineditas, 28 tentativas de 23 sensores, mais de 90 s antes de `t0`. Nenhum dos dois datasets perdeu tentativas.
  - *Como evitar.* A coleta espera pelo menos 60 s entre os gateways e o `ev-man`: para uma tentativa ser perdida dentro do ciclo, seriam necessários pelo menos quatro timeouts seguidos no mesmo sensor (chance da ordem de 1 em 100 milhões).

## 8. Dataset

Cada linha representa **uma tentativa de consulta CoAP feita por um gateway (`iot-gw`) a um sensor**, incluindo as malsucedidas. As três versões têm as mesmas 26 colunas, com nomes e valores que seguem o simulador, em inglês. O CSV usa UTF-8, vírgula como separador e ponto decimal.

### 8.1 Comparação entre as versões

| | Versão 1 | Versão 2 | Versão 3 |
|:--|--:|--:|--:|
| Execuções (com desastre / sem desastre) | 1 / 0 | 7 / 1 | 54 / 18 |
| Sensores por execução | 10 | 8–12 | 8–12 |
| Duração do ciclo (s) | 1200 | 1110–1320 | 450–1350 |
| Carga na primeira leitura (%) | 94–100 | 60–100 | 50–100 |
| Papéis (controle / degradação / falha energética / falha de rede) | 2 / 4 / 2 / 2 | 38 / 30 / 7 / 8 | 356 / 258 / 55 / 61 |
| Perturbações benignas | 0 | 15 | 103 |
| Tentativas | 2.064 | 17.842 | 103.505 |
| `normal` | 584 (28,3%) | 6.666 (37,4%) | 45.438 (43,9%) |
| `pre_disaster` | 546 (26,5%) | 3.730 (20,9%) | 17.640 (17,0%) |
| `disaster` | 415 (20,1%) | 3.632 (20,4%) | 25.679 (24,8%) |
| `post_disaster` | 519 (25,1%) | 3.814 (21,4%) | 14.748 (14,2%) |
| Disponibilidade geral | 82,6% | 89,9% | 91,1% |
| Disponibilidade no desastre | 60,2% | 75,7% | 80,0% |
| Respostas que cruzaram fronteira de fase | 5 | 13 | 82 |
| F1 macro, só nível de bateria (Random Forest) | 0,71 | 0,35 | — |
| F1 macro, melhor conjunto de atributos (Random Forest) | 0,79 | 0,56 | — |

A carga mínima da v3 é menor porque parte dos sensores já é ligada em estado degradado e descarrega durante o aquecimento. As duas últimas linhas não foram calculadas para a v3, avaliada com janelas de 60 s em `modelos/05_composicao_estados.ipynb`; as da v1 e da v2 vêm de `modelos/03_comparacao_versoes.ipynb`. Na v1, a avaliação treina em um gateway e testa no outro, dentro da única execução. Na v2, treina em sete execuções e testa na oitava. A queda mostra que a v1 permitia um atalho — o nível de bateria indicava o tempo decorrido — que a v2 removeu.

Todas as execuções das três versões terminaram com `status = completed`. Na v2, todos os 158 eventos (de 3 a 28 por execução) foram aceitos e registrados pelos sensores no máximo 0,33 s depois do agendado; na v3, todos os 774 (de 0 a 26 por execução), no máximo 0,34 s depois.

### 8.2 O que o simulador grava

O gateway do simulador (`iot-gw`) grava uma linha por consulta, inclusive quando o sensor não responde, com 12 campos:

| Campo | O que significa |
|:--|:--|
| `temperature` | Temperatura sorteada na faixa da fase em vigor (°C) |
| `pressure` | Pressão sorteada entre 1000 e 1020 hPa, em todas as fases |
| `battery` | Carga restante do sensor (%) |
| `message_id` | Número da tentativa do gateway para aquele sensor |
| `sent_time` | Relógio do gateway no envio (ns) |
| `receipt_time` | Relógio do gateway na chegada da resposta (ns); `-1` se não chegou |
| `error` | 0 respondeu, 1 sem resposta, 2 consulta pulada porque a anterior ainda estava pendente |
| `latitude`, `longitude` | Posição escrita no JSON do sensor; o simulador só a devolve |
| `uri` | Endereço CoAP do sensor na máquina, com uma porta própria |
| `uuid` | Identificador do sensor |
| `timestamp` | Relógio do sensor na resposta (s) |

Numa falha, a linha traz `error` 1 ou 2, `receipt_time` igual a `-1` e zeros em temperatura, pressão e bateria.

### 8.3 Como cada campo foi adaptado

O `organizar_dados.py` faz a mesma adaptação em todas as versões. Cada campo entra no dataset com o mínimo de mudança, e cada mudança evita uma leitura errada:

| Campo do simulador | No dataset | Adaptação | Por quê |
|:--|:--|:--|:--|
| `temperature`, `pressure`, `battery` | mesmo nome | Os zeros das falhas viram vazio | Zero não é medição: uma bateria em 0% seria lida como real e distorceria as médias |
| `message_id` | mesmo nome | Nenhuma | Ordena as tentativas de cada sensor, base da taxa de falhas |
| `sent_time` | mesmo nome | Nenhuma | O rótulo e o tempo da execução saem dele |
| `receipt_time` | mesmo nome | O `-1` das falhas vira vazio | `-1` não é horário: daria latência negativa |
| `error` | mesmo nome | Nenhuma | É um código (0, 1 ou 2), não uma grandeza; por isso não entra nos modelos, que usam `available` |
| `latitude`, `longitude` | mesmo nome | Lidas do JSON do cenário | O valor é o mesmo; o cenário é a fonte única da posição, do papel e do gateway |
| `uri` | `device_id`, `gateway_id` | O endereço vira o nome do sensor no cenário | A porta muda a cada execução; o nome (`device-01-0001`) é estável e liga a linha ao papel do sensor |
| `uuid` | não entra | Só confere se a resposta veio do sensor esperado; se não bater, o script para | Identifica, não mede |
| `timestamp` | não entra | Descartado; o `timestamp` do dataset é calculado do horário de envio | Durante as falhas, o gateway repete o horário da última resposta |

Também ficam fora as consultas antes do instante zero (o aquecimento) e depois do fim da última fase. Nenhum valor é preenchido nem interpolado: a falha continua registrada em `available` e `error`.

Os nomes das colunas e dos valores seguem a nomenclatura do simulador, em inglês.

### 8.4 Dicionário das colunas

Das 26 colunas, **9 vêm dos campos do simulador, 8 são calculadas pelo projeto e 9 vêm dos cenários**.

| Coluna | Origem | Tipo ao importar | Unidade / valores | Significado |
|:--|:--|:--|:--|:--|
| `timestamp` | 🟩 Calculada | texto ou data UTC | ISO 8601 | Instante de envio da consulta, em UTC. |
| `run_id` | 🟩 Cenário | texto | `run-XX-<t0_ns>` | Identificador da execução: nome da configuração e origem temporal registrada antes do `ev-man`. Separa execuções entre treino e teste. |
| `device_id` | 🟩 Cenário | texto | `device-01-0001`, `device-02-0006`… | Nome do arquivo de configuração do sensor. Na v2 e na v3, o mesmo nome em execuções diferentes é outro sensor. |
| `gateway_id` | 🟩 Cenário | texto | `gw-001` ou `gw-002` | Grupo de coleta definido pelas listas de gateways da configuração (`devices-01.json` e `devices-02.json`). |
| `latitude` | 🟦 Simulador | decimal | graus | Coordenada ilustrativa da configuração do sensor. Continua preenchida em falhas; não é uma localização medida na resposta. |
| `longitude` | 🟦 Simulador | decimal | graus | Coordenada ilustrativa da configuração do sensor. |
| `temperature` | 🟦 Simulador | decimal, aceita ausentes | °C | Leitura retornada pelo simulador em uma resposta válida. |
| `pressure` | 🟦 Simulador | decimal, aceita ausentes | hPa, convenção do cenário | Leitura de pressão retornada pelo simulador. A faixa não foi calibrada à localização ilustrativa. |
| `battery` | 🟦 Simulador | decimal, aceita ausentes | 0 a 100% | Carga informada na resposta válida. Não é preenchida com zero apenas porque houve falha. |
| `battery_rate_pp_min` | 🟩 Calculada | decimal, aceita ausentes | p.p./min | Descarga observada: diferença entre a carga da resposta válida mais recente feita pelo menos 60 s antes e a carga atual, dividida pelo intervalo. Ausente em falhas e no primeiro minuto de cada sensor. Mede o consumo recente sem depender da carga inicial. |
| `latency_ms` | 🟩 Calculada | decimal, aceita ausentes | ms | `receipt_time - sent_time` de uma resposta com medições, ambos gravados pelo gateway no relógio do sistema. Inclui a comunicação CoAP e eventuais retransmissões; não é o atraso configurado no JSON. |
| `drop_rate` | 🟩 Calculada | decimal | proporção de 0 a 1 | Fração de consultas sem medições válidas nas últimas até 12 tentativas deste sensor, incluindo a tentativa da linha. Conta também as tentativas anteriores a `t0` que o gateway registrou, por serem observações já disponíveis. Inclui timeouts e respostas `5.03`; não é uma medição da perda de pacotes no enlace. |
| `drop_window_n` | 🟩 Calculada | inteiro | 1 a 12 | Quantidade efetiva de tentativas usada no denominador de `drop_rate`. |
| `available` | 🟩 Calculada | inteiro | 0 ou 1 | 1 quando o gateway registrou resposta válida (`error = 0` e `receipt_time` preenchido); 0 nos demais casos. |
| `error` | 🟦 Simulador | inteiro | 0, 1 ou 2 | Código gravado pelo gateway: 0 é resposta válida; 1, sem resposta, reúne timeout e `5.03 Service Unavailable` (bateria esgotada), que o CSV do gateway não distingue; 2 indica consulta pulada porque a anterior ainda estava pendente. É um código, não uma grandeza. A contagem por tipo de falha fica em `execucao.json`, a partir de `gw-001.log` e `gw-002.log`. |
| `event_type` | 🟩 Cenário | texto | `none`, `permanent`, `transient` | Tipo do último evento agendado para o sensor até o envio, segundo o agendamento da execução (`schedule.json`) e a confirmação dos POSTs. `none` indica o estado inicial. Metadado de auditoria. |
| `event_name` | 🟩 Cenário | texto | nome do evento vigente | Nome desse evento (`Normal` antes do primeiro; nas execuções da v3 que começam em outra fase, o nome dessa fase para os sensores afetados). Um evento transitório vale até o fim de sua volta, e então retorna ao anterior. Inclui o período de transição gradual. Metadado de auditoria. |
| `device_role` | 🟩 Cenário | texto | `control`, `degradation`, `energy_failure`, `network_failure` | Papel do sensor no roteiro (`roles.json`). Metadado de auditoria. |
| `scenario_id` | 🟩 Cenário | texto | `thermal-event-v1`, `thermal-event-v2`, `thermal-event-v3` ou, na v3_ineditas, `thermal-event-v3-unseen` | Identificador do cenário definido em `cenarios/`. |
| `label` | 🟩 Cenário | texto | `normal`, `pre_disaster`, `disaster`, `post_disaster` | Fase global no instante de envio da consulta, segundo a tabela de fases da execução (`phases.csv`). |
| `elapsed_s` | 🟩 Calculada | decimal | s | `(sent_time - t0_ns) / 10⁹`: tempo relativo de envio desde a origem gravada imediatamente antes do `ev-man`. |
| `sent_time` | 🟦 Simulador | inteiro de 64 bits | nanossegundos Unix | Instante de envio no relógio civil. Preserva a precisão que a representação ISO de `timestamp` não conserva. |
| `receipt_time` | 🟦 Simulador | inteiro de 64 bits, aceita ausentes | nanossegundos Unix | Instante de recebimento de uma resposta válida, gravado pelo gateway. Vazio quando não houve resposta válida (o gateway grava `-1`). |
| `message_id` | 🟦 Simulador | inteiro | a partir de 1 | Número sequencial da tentativa no gateway, por sensor. Conta inclusive tentativas anteriores a `t0` e permite verificar se alguma tentativa deixou de ser gravada. |
| `in_transition` | 🟩 Cenário | inteiro | 0 ou 1 | Marca a transição da fase global, com a duração definida na tabela de fases (na v1: pré-desastre até 480 s, desastre até 630 s e pós-desastre até 1020 s). Os controles recebem a mesma marca temporal. |
| `crossed_phase` | 🟩 Calculada | inteiro | 0 ou 1 | 1 quando uma resposta com medições foi validada em outra fase ou depois do fim da última fase (1200 s na v1). Fica fora do treino e do teste, mas entra nas janelas das consultas seguintes (seção 6.2). |

### 8.5 Valores ausentes e zeros

Quando `available = 0`, `temperature`, `pressure`, `battery` e `latency_ms` ficam vazios. Os zeros que o gateway grava nessas tentativas são descartados (seção 8.3). Não se reaproveitam valores ou horários de respostas antigas. As informações de identidade, localização configurada, rótulo e resultado da tentativa permanecem disponíveis.

`battery = 0` só pode aparecer como medição quando uma resposta válida informar esse valor. Uma resposta `5.03` não permite inventar uma leitura de bateria: o campo fica vazio. O esgotamento é confirmado separadamente pelas respostas `5.03` registradas em `gw-001.log`/`gw-002.log` e pela verificação `energy_failure_is_permanent` de `execucao.json`.

A falta de resposta é ausência por timeout ou erro, não uma latência. A taxa de falhas é calculada sobre as tentativas registradas, e não sobre uma grade de consultas a cada 5 s.

Não há preenchimento de lacunas, interpolação ou imputação no dataset. Também não foram criadas linhas para intervalos em que nenhuma tentativa ocorreu. O intervalo solicitado é de 5 s, mas a consulta seguinte espera a tentativa anterior terminar. Timeouts de 15 s reduzem a quantidade de consultas durante degradação.

### 8.6 Importação para análise

Para trabalhar em Python, mantendo os tempos em nanossegundos como inteiros e as ausências como ausências:

```python
import pandas as pd

dados = pd.read_csv(
    "dataset/v3/dataset.csv",
    dtype={"sent_time": "Int64", "receipt_time": "Int64"},
)
dados["timestamp"] = pd.to_datetime(dados["timestamp"], utc=True)
```

Os inteiros em nanossegundos excedem a precisão numérica do Excel. Se o CSV for aberto em uma planilha, importar essas duas colunas como texto para preservar os dígitos. O arquivo original mantém os inteiros exatos.

As colunas que podem ser entrada de um modelo estão na seção 6.5. `drop_window_n` informa o suporte de `drop_rate` e pode ser usado no tratamento das janelas iniciais.

### 8.7 Valores configurados e observados

O projeto configura, o simulador sorteia. A tabela compara os dois na versão 3, para os sensores afetados, depois que a fase se instalou e sem contar as falhas de energia e de rede. Os observados batem com os configurados.

| Medida | | Normal | Pré-desastre | Desastre | Pós-desastre |
|:--|:--|--:|--:|--:|--:|
| Temperatura média (°C) | 🟩 Configurada, com `i = 1` | 26 | 33 | 43 | 32 |
| | 🟦 Observada | 26,1 | 32,9 | 42,9 | 32,0 |
| Consultas sem resposta | 🟩 Configurada, com `i = 1` | 1% | 8% | 35% | 10% |
| | 🟦 Observada | 1,4% | 7,8% | 35,3% | 10,1% |
| Atraso da resposta (s) | 🟩 Faixa configurada, com `i = 1` | 0,02 a 0,5 | 0,1 a 1,5 | 0,8 a 4 | 0,15 a 1,4 |
| | 🟦 Mediana observada | 0,08 | 0,39 | 1,42 | 0,46 |

A perda do dataset inteiro no desastre (20%) é menor que a da tabela porque inclui os sensores não afetados.

## 9. Modelos e resultados

### 9.1 Notebooks e módulos

Tudo fica em `modelos/`, menos o ambiente dos notebooks e dos testes, que fica na raiz: `pyproject.toml` (bibliotecas), `uv.lock` (versões exatas) e `.python-version` (versão do Python), no mesmo formato do simulador.

| Arquivo ou pasta | Para que serve |
|:--|:--|
| `01_analise_exploratoria.ipynb` | Análise exploratória da v1: leitura, ausentes, exemplos por classe, séries temporais, distribuições e correlações. |
| `02_modelos_iniciais.ipynb` | Modelos na v1: pré-processamento, separação treino/teste, treinamento, métricas, matrizes de confusão, curvas ROC e AUC, conjuntos de atributos, importância e análise de erros. |
| `03_comparacao_versoes.ipynb` | Comparação v1 × v2: tabela das versões, efeito relógio da bateria, avaliação deixando uma execução de fora, alarmes falsos e respostas às perguntas de revisão do cenário. |
| `04_comparacao_modelos.ipynb` | Comparação de modelos na v2: 7 modelos (incluindo SVM, Gradient Boosting e XGBoost) × 4 conjuntos de atributos × consulta isolada ou com janelas de 60 s, ajuste de hiperparâmetros, tabela comparativa, matrizes de confusão, F1 por classe e análise de erros. |
| `05_composicao_estados.ipynb` | Os sete modelos e uma regra de limiares na v3, em que variam os estados de cada execução: treino na v2 e teste na v3, execução nova e composição nova; tempo até reconhecer cada fase, resultados por composição, estados inexistentes, alarmes falsos, intensidade e evolução das fases. |
| `06_janelas_temporais.ipynb` | Tamanho das janelas na v3: janelas únicas de 15 a 300 s, combinações de uma curta com uma longa e medidas de mudança (média recente menos a anterior); F1, reação no primeiro minuto da fase, estabilidade das previsões, desempenho por classe, estabilidade da escolha e avaliação da configuração vencedora em 40 execuções inéditas (seção 3.5). |
| `comum.py` | Leitura das versões do dataset, grupos de atributos, estilo dos gráficos, treino por rodadas com os resultados guardados (`prever_rodadas`), intervalos de confiança (`intervalos_f1`), estabilidade da escolha entre configurações (`estabilidade_escolha`), recorte das transições (`recorte_transicoes`), matriz de confusão (`desenhar_matriz`) e conferência dos atributos (`conferir_atributos`). |
| `avaliar_dataset.py` | Testa os modelos em um dataset próprio (seção 9.10). |
| `classificadores.py` | Os sete modelos e a regra de limiares, com os mesmos hiperparâmetros e preparo nos notebooks 02 a 06 e no `avaliar_dataset.py`. |
| `deteccao.py` | Tempo até reconhecer cada fase e alarmes falsos por hora (seção 9.3). |
| `janelas.py` | Atributos de janela por sensor e por gateway (60 s na configuração principal, outros tamanhos e medidas de mudança no notebook 06), calculados só com resultados já conhecidos no instante de cada decisão; as respostas que cruzaram uma fronteira de fase entram nas janelas, mas ficam fora do treino e do teste (`carregar_com_janelas`). `carregar_com_roteiro` acrescenta a composição e a posição da fase, para separar execuções e analisar erros. |

### 9.2 Figuras e tabelas

Cada notebook grava suas saídas em uma pasta com o próprio nome:

```text
resultados/
└── 04_comparacao_modelos/
    ├── figuras/    f1_por_classe.png, matrizes_confusao.png, ...
    └── tabelas/    metricas_por_modelo.csv, f1_por_classe.csv, ...
```

Os nomes seguem o padrão `medida_por_recorte` e são iguais entre os notebooks quando o conteúdo é o mesmo: `metricas_por_modelo`, `metricas_por_execucao`, `f1_por_classe`, `acerto_por_papel`, `importancia_atributos`. Nos notebooks, `Saidas` (em `comum.py`) define a pasta uma única vez:

```python
saida = Saidas("04_comparacao_modelos")
saida.figura(fig, "f1_por_classe")
tabela.to_csv(saida.tabela("f1_por_classe"))
```

### 9.3 Incerteza, transições e tempo de detecção (notebooks 04 a 06)

**Intervalo de 95%.** Vem de um *bootstrap* por execução: sorteiam-se execuções inteiras, com repetição, e o F1 macro é recalculado 10 mil vezes. A unidade é a execução porque as consultas de uma mesma execução são parecidas entre si. Na v3, cada sorteio mantém nove execuções por composição. Para comparar duas configurações, usa-se o intervalo da **diferença**, com os mesmos sorteios: se ele contém zero, a diferença pode ser acaso. Dois limites: os modelos não são treinados de novo a cada sorteio, então a variação do treino não entra; e, quando a configuração foi escolhida nas mesmas execuções, o intervalo não corrige o otimismo da escolha; para isso existe a avaliação em execuções inéditas (seção 3.5).

**Transições.** O rótulo muda no início da transição, com leituras ainda parecidas com as da fase anterior. O recorte compara o acerto dentro e fora delas (`in_transition`) e mostra quanto do erro vem dessa definição, e não do modelo.

As tabelas ficam em `intervalos_por_modelo.csv` (no 06, `intervalos_janelas_escolhidas.csv`) e `acerto_nas_transicoes.csv`.

**Tempo até reconhecer uma fase (notebooks 05 e 06).** Um sensor reconhece a fase quando três consultas seguidas dele, dentro dela, são previstas corretamente: um acerto isolado não basta, e um erro no fim da fase não anula o reconhecimento. O atraso vai do início da fase até o resultado da terceira consulta ser conhecido, que pode ser a resposta ou o timeout de 15 s. Com uma consulta a cada 5 s, o mínimo fica entre 10 e 15 s. Só entram fases que começam depois de uma mudança.

Uma fase que nunca é reconhecida não é descartada, o que esconderia os piores casos, nem recebe a duração da fase como atraso, o que inventaria um valor. Ela tem a própria porcentagem e entra na mediana como maior que todas as outras; a mediana `inf` indica que mais da metade não foi reconhecida.

**Alarmes falsos por hora.** Três ou mais consultas seguidas de um sensor previstas como outra fase durante o normal formam um alarme. A contagem é dividida pelas horas de observação dos sensores em fase normal. Na volta ao normal depois de um alerta, a demora conta só como atraso, para o mesmo erro não ser contado duas vezes.

As tabelas são `deteccao_por_modelo.csv` e `atraso_por_fase.csv` no 05, e `metricas_por_janela.csv` e `atraso_por_fase.csv` no 06.

### 9.4 Versão 1 (notebooks 01 e 02)

Foram usadas 2.059 tentativas, retiradas as cinco que cruzaram uma fronteira de fase. Os atributos são somente medições observáveis: `temperature`, `pressure`, `battery`, `latency_ms`, `available` e `drop_rate`. As medições ausentes por falha foram imputadas pela mediana do treino.

O protocolo principal treina com os sensores de um gateway e testa nos do outro, e vice-versa:

| Modelo | Acurácia | F1 macro | AUC macro (ROC) |
|:--|--:|--:|--:|
| Referência (classe majoritária) | 0,28 | 0,11 | 0,50 |
| Árvore de Decisão | 0,76 | 0,76 | 0,90 |
| **Random Forest** | **0,80** | **0,79** | **0,95** |
| Regressão Logística | 0,65 | 0,64 | 0,86 |
| KNN | 0,62 | 0,61 | 0,80 |

Em `resultados/02_modelos_iniciais/`, as matrizes de confusão dos quatro modelos estão em `figuras/matrizes_confusao_por_gateway.png` e `figuras/matrizes_confusao_divisao_aleatoria.png`. As curvas ROC um-contra-todos estão em `figuras/curvas_roc.png`, e as AUCs por classe em `tabelas/auc_por_classe.csv`.

- Somente com sensores, o F1 macro fica entre 0,31 e 0,39. Com sensores e rede, sobe para até 0,55. Com todos os atributos, chega a 0,79.
- **A bateria sozinha atinge 0,71.** Em uma única execução, ela decresce monotonicamente e funciona como um relógio do ciclo. Por isso, os resultados são otimistas e não mostram generalização. O notebook discute esse efeito e propõe como tratá-lo.
- A divisão aleatória 70/30 deu resultados próximos aos da divisão por gateway (Random Forest 0,82), e a validação cruzada de 5 partes, 0,81 ± 0,02. Nesta execução, compartilhar sensores entre treino e teste inflou pouco o resultado.

### 9.5 Versão 2 e comparação (notebook 03)

Na v2, os modelos são treinados com sete execuções e testados na oitava, que não viram, e as previsões das oito rodadas são reunidas. Random Forest, F1 macro:

| Atributos | v1 (por gateway) | v2 (uma execução de fora) |
|:--|--:|--:|
| Sensores | 0,39 | 0,34 |
| Sensores + rede | 0,55 | 0,44 |
| Apenas nível de bateria | 0,71 | 0,35 |
| Sensores + rede + nível de bateria | 0,79 | 0,51 |
| Sensores + rede + taxa de bateria | 0,72 | **0,56** |

- **O efeito relógio desapareceu na v2**: o nível de bateria sozinho cai de 0,71 para 0,35, perto do acaso (0,25). A taxa de descarga (`battery_rate_pp_min`) é o substituto útil.
- **Rede e bateria continuam ajudando**: sensores 0,34 → com rede 0,44 → com taxa de bateria 0,56.
- **Os controles limitam a classificação por consulta**: eles somam 43% das consultas das fases críticas e quase sempre são previstos como `normal`. Nos sensores afetados, o F1 macro é 0,77. Isso indicou que a melhoria seguinte estava na unidade de decisão (janelas de tempo e agregação por gateway), e não em novas variações do cenário.
- **Alarmes falsos**: na execução sem desastre, 20% das consultas foram classificadas como alguma fase de desastre.
- A divisão aleatória 70/30 da v2 dá 0,63, contra 0,56 com execuções separadas.

### 9.6 Comparação de modelos (notebook 04)

Dataset v2, sempre testando em uma execução que o modelo não viu. Configuração principal: sensores + rede + bateria (taxa de descarga), com janelas de 60 s do sensor e do gateway.

| Modelo | F1 macro | Acurácia | F1 por execução | Alarmes falsos (execução sem desastre) |
|:--|--:|--:|--:|--:|
| **SVM** | **0,81** | **0,83** | 0,80 ± 0,02 | 0,1% |
| **Random Forest** | 0,80 | 0,82 | 0,79 ± 0,04 | 0,1% |
| Gradient Boosting | 0,79 | 0,81 | 0,77 ± 0,05 | 2,0% |
| Regressão Logística | 0,79 | 0,82 | 0,78 ± 0,04 | 0,2% |
| XGBoost | 0,77 | 0,80 | 0,76 ± 0,05 | 2,3% |
| KNN | 0,76 | 0,79 | 0,75 ± 0,03 | 0,8% |
| Árvore de Decisão | 0,72 | 0,75 | 0,71 ± 0,04 | 6,2% |

Hiperparâmetros padrão. O ajuste por validação cruzada agrupada por execução muda o F1 macro de −0,01 a +0,03, e, ajustados, SVM e Random Forest empatam (0,81). Com os hiperparâmetros padrão, a diferença entre os dois não é significativa (+0,007, de −0,013 a 0,031). O Random Forest segue como modelo principal nos notebooks 05 e 06, e o SVM como confirmação.

- **As janelas são o maior ganho:** +0,22 a +0,29 de F1 macro em todos os modelos (Random Forest: 0,56 → 0,80). Os controles, antes quase sempre previstos como `normal` (de 3% a 5% de acerto nas fases críticas), passam a acertar de 55% a 82%.
- **Rede e bateria melhoram todos os modelos.** Com janelas, o F1 macro vai de 0,61–0,68 (só sensores) a 0,72–0,81 (conjunto completo).
- **Atributos mais importantes:** taxa de descarga média do gateway, temperatura máxima do gateway, taxa de descarga do sensor e fração de falhas do gateway.
- **Erros restantes:** concentram-se no primeiro minuto de cada fase, porque a janela ainda contém a fase anterior. O pós-desastre é confundido com o desastre (23%), e o pré-desastre com o normal (14%).

### 9.7 Composição dos estados (notebook 05)

A v3 tem oito composições, com nove execuções cada: só normal, desastre súbito, alerta que não evolui, ciclo completo, começo fora do normal, entre outras. A intensidade e a evolução de cada fase (rápida, gradual, lenta, brusca, progressiva) também variam. Configuração principal do notebook 04, F1 macro:

| Modelo | Treino na v2, teste na v3 | v3, execução nova | v3, composição nova |
|:--|--:|--:|--:|
| Random Forest | 0,78 | **0,84** | **0,80** |
| SVM | **0,79** | 0,81 | 0,79 |
| Regressão Logística | 0,78 | 0,76 | 0,74 |
| Random Forest sem janelas | 0,55 | 0,57 | 0,55 |

**Os sete modelos e uma regra de limiares.** O notebook também repete na v3 a comparação do 04, com intervalo de 95% da diferença para o Random Forest (`intervalos_entre_modelos.csv`). Serve para conferir se a ordem obtida na v2 se mantém, e não para escolher outro modelo. A referência sem modelo é uma regra de três perguntas sobre as janelas de 60 s do gateway:

1. A descarga média da bateria chegou ao limiar? Desastre.
2. Senão, a temperatura máxima ficou abaixo do limiar? Normal.
3. Senão, a fração de falhas chegou ao limiar? Pós-desastre, porque os sensores sem energia não voltam. Se não, pré-desastre.

A forma da regra foi definida pelos valores da seção 2.3, antes de ver qualquer resultado. Só os três limiares são calibrados, no treino de cada rodada, com as mesmas divisões dos modelos (`limiares_da_regra.csv`). O pré e o pós-desastre têm quase a mesma temperatura e a mesma descarga, e por isso a terceira pergunta é o ponto fraco esperado.

- **Os modelos dependem pouco da sequência da v2.** Treinado só nela, o Random Forest chega a 0,78 nas composições novas, contra 0,80 na própria v2.
- **Uma composição nunca vista custa pouco:** de 0,02 a 0,04 de F1 macro.
- **Estados que não existem na execução são raros:** de 2% a 5% das consultas com janelas, contra 11% a 14% sem elas.
- **A volta ao normal é reconhecida com atraso.** Depois de um alerta que não evolui, pouco acerto no primeiro minuto (0% a 15%) e de 83% a 97% depois de 150 s. Por isso, essa é a composição mais difícil (0,75 com ela fora do treino).
- **A evolução das fases pesa mais do que a composição.** Pós-desastre lento: 53% a 56% de acerto; desastre progressivo: 80% a 82%, contra 88% no brusco. Com o modelo da v2, que só viu desastres bruscos, o progressivo cai para 67%.
- **Pré-desastre intenso já no início** é difícil para o Random Forest (56% a 71%), e menos para o SVM (73% a 87%).

### 9.8 Janelas temporais (notebook 06)

Tamanho das janelas na v3: 25 configurações (janelas únicas de 15 a 300 s, combinações de uma curta com uma longa e medidas de mudança), todas nas duas avaliações. F1 macro:

| Configuração | RF, execução nova | RF, composição nova | SVM, execução nova | SVM, composição nova |
|:--|--:|--:|--:|--:|
| 60 s (configuração principal) | 0,84 | 0,80 | 0,81 | 0,79 |
| 30 s + 180 s | 0,87 | **0,82** | 0,88 | **0,84** |
| 30 s + 300 s | **0,90** | 0,81 | **0,89** | 0,82 |

- **Combinar uma janela de 30 s com uma de 120 ou 180 s ganha nas duas avaliações** no Random Forest (+0,02 a +0,03). No SVM, só 30 s + 180 s foi testada, e também ganha nas duas (+0,06 e +0,05). A combinação vem com reação mais rápida e menos trocas de previsão. O ganho maior está no pós-desastre: o atraso mediano cai de 86 s para 67 s.
- **Janelas longas demais decoram a sequência das fases.** Com 300 s, o ganho em execução nova quase some em composição nova, e, no Random Forest, muitos sensores deixam de reconhecer a volta ao normal.
- **Sozinha, nenhuma janela supera a de 60 s**, e as medidas de mudança acrescentam pouco (cerca de +0,01 com janelas curtas).
- **A regra de escolha decide.** Sorteando execuções, a maior média das duas avaliações escolhe 30 s + 300 s em 82% das vezes, e o maior pior caso escolhe 30 s + 180 s em 73% (`estabilidade_escolha.csv`).

**Execuções inéditas** (seção 3.5). A regra escrita antes da coleta, a maior média, levou 30 s + 300 s ao teste. Na medida principal, a do Random Forest, o ganho sobre a janela de 60 s foi confirmado em execução nova (+0,051, de 0,035 a 0,069) e não em composição nova (+0,001, de −0,022 a 0,025); lá, 60% dos sensores nunca reconheceram a volta ao normal. No SVM, medida secundária, o ganho aparece nas duas avaliações (+0,069, de 0,054 a 0,087, e +0,023, de 0,004 a 0,044), e todos os sensores reconheceram a volta ao normal. A janela de 60 s manteve o resultado da v3 (Random Forest 0,84 e 0,81) e ficou 0,21 a 0,22 acima da regra de limiares (`intervalos_execucoes_ineditas.csv`, `metricas_execucoes_ineditas.csv`).

A configuração recomendada continua a de 60 s (`JANELAS_FINAIS`): a medida principal não confirmou o ganho nas duas avaliações, e o do SVM, secundário, não muda essa decisão. As combinações de 30 s com 120 ou 180 s ficam como hipótese: ganharam na v3, mas não passaram por execuções inéditas.

### 9.9 Executar um notebook só

```bash
python3 reproduzir.py modelos 05        # ou mais de um: modelos 05 06
```

O `uv` cria o ambiente na primeira vez. Cada notebook confere o resultado gravado pelo anterior: rode o 04, o 05 e o 06 nessa ordem.

| Notebook | Tempo aproximado |
|:--|--:|
| 01 e 02 | 2 min |
| 03 | 4 min |
| 04 | 1h30 (estimativa: o ajuste foi medido em partes) |
| 05 | 45 min |
| 06 | 4 h |

Os notebooks 02 a 06 guardam os treinos em `modelos/.previsoes/`, fora do git (`guardar` e `prever_rodadas`, em `comum.py`). Uma execução interrompida continua de onde parou, e mudar só um gráfico, uma tabela ou um texto não treina nada de novo. Se os dados, os atributos, o modelo, a divisão, o código do treino ou a versão das bibliotecas mudarem, o treino é refeito. O código do treino inclui as funções e classes de `modelos/` que ele usa; comentários e formatação não contam. Para nada escapar, o treino precisa chamar essas funções pelo nome; as formas que esconderiam uma mudança (`modulo.funcao`, `functools.partial`, `functools.cache`) são recusadas com erro. Cada arquivo tem também a nota de cada classe, para análises futuras. Para forçar tudo do zero, apague a pasta.

### 9.10 Avaliar um dataset próprio

`python3 reproduzir.py avaliar PASTA` testa o Random Forest e o SVM no dataset gerado pela etapa `dataset` (seção 2.7). Leva de 3 a 10 min. Os atributos, os parâmetros e as regras são os da configuração principal dos notebooks, com a janela definida em `JANELAS_FINAIS`, em `janelas.py`.

- **Treino na v3:** os modelos são treinados com as 72 execuções da v3 e preveem todas as execuções do dataset, que nunca viram. É o resultado principal: mostra se os modelos do projeto servem para o cenário novo.
- **Treino no próprio dataset:** só com oito execuções ou mais. Cada execução é prevista por modelos treinados nas outras; acima de 24 execuções, sai uma repetição inteira de cada vez. Se uma fase só aparece em uma execução, essa parte é pulada. Comparar as duas mostra quanto se perde por não treinar no cenário novo.

O F1 macro é a média das fases presentes no dataset e, com oito execuções ou mais, vem com o intervalo de 95% por execução (seção 9.3). "Alarmes falsos" é a fração das consultas em `normal` previstas como outra fase, e "crise prevista como normal", o contrário. As saídas ficam em `PASTA/resultados/`: `tabelas/metricas_por_modelo.csv`, `tabelas/metricas_por_fase.csv` e `figuras/matrizes_confusao.png`.

Serve para testar cenários novos, e não para escolher a configuração dos modelos do projeto: para isso valem a v3 e a avaliação em execuções inéditas (seção 3.5).

## 10. Limites

| Limite | O que significa na prática |
|:--|:--|
| As leituras não têm memória | Cada temperatura é sorteada sem relação com a anterior nem com a dos vizinhos. Um sensor normal pode marcar 21 °C e, 5 s depois, 31 °C: o que informa é a faixa, não a curva |
| A pressão não distingue as fases | A faixa é a mesma em todas |
| Os sensores afetados mudam de fase juntos | O desastre não se espalha de um para outro |
| O rótulo é do ambiente, não do sensor | Um sensor não afetado recebe `disaster` mesmo com leituras normais |
| O rótulo muda no início da transição | Nos primeiros instantes, as leituras ainda se parecem com as da fase anterior (`in_transition = 1`) |
| Os valores não foram calibrados | Um bom resultado aqui não garante o mesmo em campo. O dataset serve para comparar métodos em condições controladas |
| As composições, o epicentro e as perturbações são hipóteses | São escolhas de modelagem, sem base em incidentes reais |
| Há poucas execuções | Oito na v2 são poucas para estimativas precisas. As nove por composição da v3 permitem analisar a composição, a intensidade e a evolução separadamente, mas cada cruzamento entre elas tem só uma ou duas |
| As execuções inéditas vêm do mesmo gerador | Elas usam as mesmas faixas e hipóteses da v3: não mostram como os modelos se sairiam em outro simulador ou em campo |
| O plano da v3 foi refeito depois de uma primeira coleta | A mudança equilibrou as intensidades e as evoluções, e todas as execuções foram coletadas de novo (seção 3.2). As fases, as faixas de valores e os modelos testados não mudaram |

## 11. Fontes

- `referencias/TCC_v4.pdf`, seções 1.4 e 3.1: objetivos do estudo e comparação entre sensores e atributos de infraestrutura.
- `referencias/Manual_IoTEventSim.pdf`, seções 6, 10 e 13: estrutura dos JSONs, operação dos gateways e agendamento de eventos.
- Código do simulador em `iot-sim-main/src/iot_sim/`: `model.py`, `sensor.py`, `network.py`, `battery.py`, `sim.py`, `batch.py`, `gw.py` e `evman.py`.

As faixas e taxas dos cenários foram propostas neste trabalho; não foram extraídas do artigo do IoTEventSim.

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
