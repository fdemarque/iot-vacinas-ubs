# Relatório Técnico: Monitoramento Inteligente da Cadeia do Frio para Geladeiras de Vacinas em UBS

Este documento apresenta a especificação e arquitetura técnica para um sistema de Internet das Coisas (IoT) voltado ao monitoramento e telemetria de refrigeradores de imunobiológicos em Unidades Básicas de Saúde (UBS).

## 4.1 Definição do Problema e Contextualização

A conservação de vacinas exige a manutenção rigorosa da cadeia de frio. A exposição de imunobiológicos a temperaturas fora da faixa ideal de +2°C a +8°C acarreta a perda de potência ou inativação das doses. O cenário atual em diversas UBS envolve medições manuais e reativas, o que aumenta a vulnerabilidade a quedas de energia, falhas de vedação ou mau funcionamento dos equipamentos de refrigeração.

**Impactos Principais:**
- **Financeiro:** Descarte de lotes custosos, acarretando enorme desperdício de recursos públicos e dificultando o repasse contínuo de verbas.
- **Sanitário:** Risco elevado de aplicação de vacinas ineficazes, o que compromete a imunização da população e enfraquece o controle epidemiológico de doenças evitáveis.

O objetivo do sistema IoT proposto é automatizar a coleta e permitir o monitoramento contínuo em tempo real, mitigando esses riscos através de alertas precoces e ações corretivas ágeis.

## 4.2 Modelagem da Aquisição de Dados

Para validar a solução via simulação (sem adoção de hardware físico preliminar), construiu-se uma série temporal sintética que mimetiza o comportamento real dos sensores termistores nas UBS:
- **Variável Monitorada:** Temperatura interna (°C).
- **Frequência de Coleta:** 1 leitura a cada 5 minutos (12 leituras por hora).
- **Características dos Dados Sintéticos (Gerados em Script):**
  - **Margem de Operação Normal:** Flutuações térmicas normais da operação da geladeira (2°C a 8°C).
  - **Ruído Contínuo do Sensor:** Injeção de ruído gaussiano que simula a instabilidade de conversores A/D e imprecisão da medição eletrônica.
  - **Lacunas de Conexão:** Inserção de valores não-numéricos (`NaN`) representando a perda momentânea de pacotes de dados por instabilidades em redes sem fio locais.
  - **Outliers / Anomalias:** Adição intencional de picos súbitos de temperatura na casa dos 15°C, mimetizando o esquecimento de uma porta aberta prolongada ou falha crítica de compressor.

## 4.3 Comunicação e Arquitetura de Transmissão

A aquisição e envio dos dados utilizam o protocolo **MQTT** (Message Queuing Telemetry Transport). A escolha do MQTT justifica-se por ser um protocolo extremamente leve, fundamentado no modelo *publish/subscribe*, o que o torna ideal para telemetria intermitente, redes com restrição de banda e dispositivos com baixo consumo de energia.

**Fluxo de Transmissão:**
1. **Sensor de Temperatura:** Mede o dado analógico e digitaliza via microcontrolador.
2. **Gateway Edge (Local na UBS):** Centraliza as leituras dos sensores via WiFi ou Bluetooth e atua como cliente MQTT.
3. **Broker MQTT (Nuvem):** O Gateway publica (*publish*) os dados no Broker na Nuvem. Sistemas de processamento backend inscrevem-se (*subscribe*) nestes tópicos para extrair os dados em tempo real.

## 4.4 Pipeline de Pré-processamento de Dados

Devido à natureza dos sensores e das redes intermitentes, os dados brutos chegam com inconsistências que requerem um pipeline robusto. O script Python implementa as seguintes técnicas sequenciais de Data Engineering:

1. **Tratamento de Lacunas (Interpolação Linear):** Valores ausentes (`NaN`) gerados por perda de pacotes da rede são reconstruídos baseando-se na proximidade e tendência temporal dos pontos de leitura válidos mais próximos.
2. **Remoção de Outliers:** Utilizando desvios padrão, as medições que representam erros irreais e instantâneos de leitura do sensor (picos anômalos isolados) são detectadas, removidas e novamente interpoladas para evitar disparos de falsos positivos na operação.
3. **Filtro de Média Móvel (Moving Average):** Uma janela deslizante é aplicada sobre a série para suavizar o ruído branco contínuo de aferição, estabilizando a oscilação do sinal de temperatura.

**Análise Descritiva:** Este pipeline separa o ruído da variação térmica real. A visualização comprova que os dados filtrados tornam-se altamente confiáveis, refinando a base de dados que alimentará motores de alarme ou análises preditivas.

## 4.5 Armazenamento e Modelagem de Dados

Para a persistência em escala dessa telemetria, determina-se o uso de um **Time-Series Database (TSDB)**, tal como o **InfluxDB**. 

- **Justificativa Técnica:** Bancos TSDB foram arquitetados especificamente para lidar com *timestamps*, oferecendo altíssima performance em gravação sequencial intensa (append-only) e compactação otimizada, permitindo queries complexas de agregação temporal de forma extremamente veloz.
- **Política de Retenção (Data Lifecycle):** 
  - *Hot Storage (Granularidade fina - 5 min):* Retidos por 30 dias para os dashboards táticos de tempo real e auditoria imediata.
  - *Cold Storage (Downsampling para média horária/diária):* Retidos por anos para análise de tendências sazonais, auditorias regulatórias da ANVISA e treinamento de modelos de Machine Learning.

## 4.6 Integração de Dados e Arquitetura do Sistema

A solução orquestra a inteligência utilizando o paradigma **Edge-to-Cloud**:
- **No Edge (Gateway Local):** Ocorre o processamento preliminar, com filtragem simples de ruído e monitoramento offline contra limites rígidos para acionamento de um alarme ou LED na própria unidade, garantindo resiliência se a internet cair.
- **Na Nuvem (Cloud):** Ocorre a consolidação robusta do pipeline, o armazenamento no TSDB (InfluxDB) e a avaliação cruzada do comportamento de dezenas de refrigeradores em toda a rede de saúde.

## 4.7 Visualização de Dados

O retorno imediato do valor de IoT manifesta-se em painéis visuais (*Dashboards*). Como prova de conceito do pipeline, o projeto utiliza a biblioteca **Matplotlib** em Python, exportando um comparativo (`comparativo_pipeline.png`) claro entre "Dados Brutos" (instáveis e falhos) e "Dados Processados" (suavizados e confiáveis).

No cenário de produção, essa visualização migrará para uma ferramenta profissional como o **Grafana**, onde o TSDB atua como *datasource*. Nela, são estabelecidos painéis com *Thresholds* visuais explícitos (limites de 2°C e 8°C) integrados a alertas (e.g., e-mail ou Telegram) que notificam de imediato os responsáveis pela conservação quando a temperatura filtrada violar os parâmetros de segurança.

## 4.8 Qualidade da Documentação e Justificativas Técnicas

*Apoio de IA Generativa:* Este texto foi estruturado e revisado com o apoio de Inteligência Artificial Generativa. Os prompts foram elaborados com diretrizes de engenharia de dados e arquitetura IoT sênior para garantir uma modelagem acadêmica e técnica rigorosa, assim como para apoiar a implementação programática (script em Python) da simulação de ruídos, anomalias e estruturação do pipeline de pré-processamento temporal.
