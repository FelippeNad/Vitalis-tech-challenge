# Proposta de Automação Inteligente — Vitalis

**Objetivo:** desenvolver uma solução de automação inteligente para o atendimento e agendamento de exames da Vitalis, integrando a interpretação de pedidos médicos, a validação das regras dos convênios, o acompanhamento de autorizações e a organização dos agendamentos. A solução busca reduzir tarefas manuais, diminuir o tempo de atendimento, prevenir glosas e melhorar a experiência dos pacientes, mantendo a intervenção humana nos casos necessários.

## 1. Contexto e desafios

Com base nas informações fornecidas, a Vitalis recebe aproximadamente 9 mil solicitações mensais, sendo cerca de 70% pelo WhatsApp. O tempo médio de resposta pelo WhatsApp é estimado em aproximadamente 5 horas, enquanto as glosas representam perdas estimadas em R$ 60 mil mensais, principalmente por exames realizados sem autorização ou fora da periodicidade permitida.

Atualmente, o atendimento depende de consultas manuais a diferentes sistemas e planilhas, o que aumenta o trabalho operacional, dificulta o acompanhamento das autorizações e pode contribuir para atrasos e erros.

Diante desse cenário, propomos uma implementação gradual, começando por um motor de regras determinístico para validar exames e prevenir erros operacionais. As etapas seguintes contemplam a integração com os sistemas existentes e a automação progressiva do atendimento e agendamento.

Os indicadores apresentados foram informados pela Vitalis e ainda precisam ser validados. A viabilidade das integrações e as estimativas de implementação também dependem de confirmações durante o projeto.


## 2. Processo atual e participação das pessoas

O processo abaixo reproduz o relato do cliente. A posição exata da consulta ao histórico no atendimento atual não foi informada.

| Etapa | Sistema ou informação | Participação humana atual |
|---|---|---|
| 1. Receber solicitação | WhatsApp, telefone ou site; foto do pedido no fluxo descrito | Atendentes recebem e conduzem o contato. |
| 2. Ler e identificar exames | Pedido médico, frequentemente manuscrito | Atendentes interpretam o pedido. |
| 3. Conferir convênio e regras | Planilha de autorização, idade e periodicidade | Atendentes conferem; supervisora atualiza a planilha quando a operadora avisa. |
| 4. Consultar informações necessárias | LabSys contém o histórico e tem API REST, usada hoje para envio de resultados ao site | Responsável, frequência e procedimento atual de consulta do histórico precisam de confirmação. |
| 5. Solicitar autorização, quando exigida | Portal SaúdeMais; portal VivaCoop com captcha; processos das menores não documentados | Atendentes fazem os pedidos. A equipe mantém contato com o paciente durante a espera. |
| 6. Acompanhar decisão | Operadora; resposta pode levar de minutos a dias | Atendentes acompanham; forma e frequência não informadas. |
| 7. Consultar unidade e marcar horário | Planilha de capacidade das unidades e AgendaFácil, sem API | Atendentes consultam e agendam manualmente na tela. |
| 8. Informar unidade e preparo | Comunicação com paciente | Atendentes enviam as orientações. |


## 3. Perguntas para Marcelo

### Prioridade alta

1. **Composição das glosas:** Como se distribuem os aproximadamente R$ 60 mil mensais em glosas entre exames realizados sem autorização, repetições fora do prazo permitido e eventuais outras causas? Existem outros fatores que corroboram esse valor?

   **Por que importa:** verificar se as regras de validação previstas atacam todas as causas relevantes das perdas financeiras ou se existem outras situações a prevenir.

2. **Processos das operadoras menores:** Como funciona atualmente o processo de autorização nas operadoras menores? Há etapas ou procedimentos comuns entre elas que poderiam ser automatizados mesmo sem integração direta com cada sistema?

   **Por que importa:** identificar oportunidades de criar um fluxo central reutilizável, com adaptações específicas por operadora, sem depender da automação integral de todos os portais.

3. **Critérios para revisão humana:** Quais critérios o laboratório utiliza para determinar que um pedido médico necessita de revisão humana? Existem situações em que a conferência é obrigatória, mesmo quando a IA não identifica divergências?

   **Por que importa:** estabelecer limites seguros para a automação e definir quando uma solicitação deve ser encaminhada aos atendentes.

4. **Possibilidade de agendamento parcial:** Quando uma solicitação contém vários exames e apenas alguns estão liberados, o laboratório permite agendar os exames liberados enquanto os demais aguardam autorização?

   **Por que importa:** definir o fluxo operacional futuro e avaliar se será necessário controlar liberações e agendamentos individuais por exame. No código mínimo do teste, será respeitada a regra R10: a solicitação inteira só fica pronta quando todos os exames estão liberados ou autorizados.

### Prioridade média

5. **Origem dos atrasos nas autorizações:** Os atrasos nas autorizações estão concentrados em determinados exames ou convênios? Quanto do tempo de espera se deve à análise da operadora e quanto às etapas manuais executadas pelos atendentes?

   **Por que importa:** separar atrasos que a automação pode reduzir daqueles que dependem de decisões externas.

6. **Alternativas para o AgendaFácil:** Existe alguma possibilidade de integração com o AgendaFácil já discutida com o fornecedor? Como funciona atualmente a consulta de horários disponíveis, o envio das opções ao paciente e a confirmação do horário escolhido?

   **Por que importa:** Compreender o fluxo completo de agendamento e avaliar as possibilidades de integração com o AgendaFácil, identificando como são consultados os horários, como o paciente realiza sua escolha e como a disponibilidade é verificada antes da confirmação, evitando conflitos de agendamento.

7. **Pagamento no atendimento particular:** Como funciona atualmente o pagamento dos exames particulares? Ele precisa ser confirmado antes do agendamento ou pode ser realizado no dia do exame?

   **Por que importa:** esclarecer se a automação do atendimento particular exigirá alguma verificação de pagamento ou integração financeira. O teste já determina o cálculo do preço e a dispensa de autorização para particulares.

### Prioridade complementar

8. **Gargalos dentro do atendimento:** Quais etapas do atendimento consomem mais tempo dos atendentes — leitura do pedido, conferência das regras, solicitação de autorização, consulta de horários ou comunicação com o paciente? O laboratório possui alguma medição desses tempos?

   **Por que importa:** orientar a priorização por etapa, em vez de repetir os números de volume por canal e tempo médio no WhatsApp já informados pelo cliente.

9. **Tratamento de pedidos ilegíveis ou ambíguos:** Como a equipe procede atualmente quando recebe pedidos médicos ilegíveis, incompletos ou com informações ambíguas? Existe um procedimento padronizado para solicitar esclarecimentos?

   **Por que importa:** definir situações de exceção e os pontos em que a identificação automática deve interromper o fluxo e solicitar revisão ou nova informação.

## 4. Arquitetura proposta

### 4.1. Protótipo técnico — entrega do desafio

**Decisão adotada:** O protótipo técnico será composto por um adaptador de arquivos, um motor de regras determinístico e uma camada de processamento responsável por consolidar os resultados das solicitações em JSON.

![Arquitetura do MVP local](docs/diagrams/mvp-local.png)

Não há chamadas externas, banco, LLM, agendamento efetivo ou envio de mensagens no MVP local. Os resultados são arquivos; não existe fila humana persistente nessa versão.

### 4.2. Arquitetura da solução completa

O desenho abaixo é uma **recomendação de arquitetura futura**. Conectores sem contrato documentado são fronteiras planejadas, não integrações disponíveis.

![Arquitetura futura](docs/diagrams/Arquitetura-futura.png)


### 4.3. Responsabilidades e tecnologias

A arquitetura proposta separa as tecnologias utilizadas no MVP local daquelas recomendadas para a evolução do sistema. As escolhas consideram desempenho, confiabilidade, custo computacional e facilidade de manutenção.

#### 4.3.1. Tecnologias do Protótipo técnico

| Componente | Tecnologia | Justificativa |
| :--- | :--- | :--- |
| Motor de regras | Python | Execução de regras determinísticas, auditáveis e testáveis. |
| Identificação de exames | Normalização de texto e dicionários Python | Identificação rápida por nomes e sinônimos, com baixo custo computacional e sem dependência de LLM. |
| Entrada e saída de dados | CSV e JSON | Utilização dos formatos fornecidos pelo desafio, sem necessidade de banco de dados. |
| Testes automatizados | pytest | Validação das regras de negócio, exceções e casos de fronteira. |

#### 4.3.2. Tecnologias previstas para a evolução

| Componente | Tecnologia sugerida | Justificativa |
| :--- | :--- | :--- |
| Atendimento | WhatsApp Business Platform | Integração com o principal canal de comunicação dos pacientes. |
| Leitura de pedidos médicos | OpenCV + OCR; VLM sob avaliação | Extração de informações de imagens, incluindo a avaliação de alternativas para pedidos manuscritos. |
| Serviço principal | FastAPI + Pydantic | Desenvolvimento de APIs REST, validação de dados e comunicação entre componentes. |
| Regras de negócio | Motor Python reutilizado | Centralização das validações e independência em relação aos sistemas externos. |
| Persistência | PostgreSQL | Armazenamento consistente de solicitações, autorizações, protocolos e histórico de alterações. |
| Autorizações | HTTPX + processamento assíncrono | Integração com a SaúdeMais e acompanhamento de autorizações sem bloquear outros atendimentos. |
| Agendamento assistido | Interface web integrada ao motor de regras, com FastAPI e React ou HTMX | Centralizar as informações dos pacientes, apresentar exames liberados, unidades compatíveis e orientações, além de facilitar a consulta e a confirmação manual dos horários no AgendaFácil enquanto não houver integração automática disponível. |
| Implantação | Docker | Padronização do ambiente, isolamento de dependências e facilidade de implantação. |

As tecnologias da evolução representam recomendações iniciais e deverão ser validadas conforme os requisitos operacionais, a disponibilidade das integrações e os resultados de testes de desempenho e qualidade. O MVP local não depende de serviços externos, modelos de IA ou banco de dados.

## 5. Onde entram IA, regras e pessoas

A solução combina inteligência artificial, regras determinísticas e intervenção humana, utilizando cada abordagem nas atividades em que oferece maior confiabilidade e eficiência.

| Responsável | Atuação | Justificativa |
| :--- | :--- | :--- |
| **Inteligência Artificial** | Interpretar imagens de pedidos médicos, extrair os exames solicitados e auxiliar na comunicação com os pacientes. | Reduzir o trabalho de leitura e interpretação manual, utilizando OCR e modelos multimodais conforme a necessidade. |
| **Motor de regras determinístico** | Identificar exames pelo catálogo, validar periodicidade, idade mínima, necessidade de autorização, unidades compatíveis e preparo. | Garantir decisões reproduzíveis e auditáveis, sem depender de interpretações probabilísticas para aplicar regras dos convênios. |
| **Operadoras de saúde** | Analisar e conceder ou negar autorizações quando exigidas. | A decisão de autorização pertence à operadora e deve ser obtida por integração ou registrada após atendimento manual. |
| **Atendentes** | Resolver pedidos ambíguos, conferir informações duvidosas, tratar negativas e pendências documentais e executar operações que ainda não possuem integração automática. | Manter a segurança do atendimento e garantir a continuidade dos processos diante de exceções ou limitações técnicas. |
| **Interface de atendimento** | Centralizar solicitações pendentes, disponibilizar dados para cópia, apresentar unidades compatíveis e auxiliar no agendamento pelo AgendaFácil. | Reduzir tarefas repetitivas e facilitar o trabalho dos atendentes enquanto a integração automática com a agenda não estiver disponível. |

### Limites da automação

No MVP local do desafio, a identificação dos exames será realizada exclusivamente por nomes e sinônimos presentes no catálogo, sem utilização de LLM, OCR ou serviços externos.

Na evolução da solução, a IA será responsável por auxiliar na interpretação dos pedidos médicos, mas não poderá autorizar exames, definir regras dos convênios ou escolher arbitrariamente entre identificações ambíguas. Essas decisões continuarão sujeitas às validações determinísticas e, quando necessário, à revisão humana.

O objetivo de longo prazo é automatizar o atendimento desde o recebimento do pedido até a confirmação do agendamento. Entretanto, a automação integral dependerá da disponibilidade e da validação das integrações com os sistemas externos, mantendo os atendentes responsáveis pelas exceções e operações que ainda exijam intervenção manual.

## 6. Escopo e decisões do Protótipo técnico

### 6.1. Identificação de exames — R1

**Decisões adotadas:**

- Construir um índice em memória a partir do nome e dos sinônimos de cada registro de `exames.csv`.
- Normalizar maiúsculas/minúsculas, acentos e espaços extras, tanto no catálogo quanto na entrada.
- Associar cada termo normalizado a todos os códigos internos correspondentes. Nome e sinônimo do mesmo código não contam como dois candidatos.
- Uma correspondência identifica o exame; nenhuma retorna `NAO_IDENTIFICADO`; mais de um código retorna `AMBIGUO`, preservando os candidatos.
- Preservar o texto original recebido e não adivinhar o exame com LLM ou aproximação textual.

**Fato dos dados:** o termo “colesterol” corresponde a `PERFIL-LIP` e `COL-T`; “eletrocardiograma” não está no catálogo. Esses casos exigem orientação humana, sem seleção automática de candidato.

### 6.2. Elegibilidade e periodicidade

| Regra ou tema | Requisito fornecido ou decisão adotada |
|---|---|
| Particular — R2 | Dispensa autorização e regras de operadora. Calcular total pelos preços do catálogo. |
| Referência temporal — R3 | Utilizar `data_solicitacao` como referência para o cálculo da periodicidade. **Premissa adotada:** o enunciado não especifica qual data deve ser utilizada; essa escolha deverá ser validada com o laboratório, especialmente em relação à data prevista de realização do exame. |
| Histórico — R3 | Procurar o mesmo paciente e código interno, sem restringir pela operadora anterior. |
| Regra aplicável — R3 | Aplicar a periodicidade do convênio atual para aquele código interno. |
| Fronteira — R3 | Bloquear quando o intervalo for menor que o mínimo; permitir igualdade. Passar nessa verificação não substitui outras regras. |
| Efeito do bloqueio — R3 | Exame bloqueado não gera pedido à operadora; vale também para exames sem autorização prévia. |
| Idade — R4 | Bloquear quando a idade informada for menor que a mínima. |
| Regra ausente | Conforme o enunciado, ausência de registro para operadora/exame significa ausência de autorização exigida e de limites no teste. |
| Autorização no mínimo — R10 | Exame identificado e elegível que exige autorização fica `AGUARDANDO_AUTORIZACAO`. Não há pedido HTTP. |
| Unidades e preparo — R9 | Usar os exames liberados; unidades da cidade do paciente que realizem todos eles; maior jejum desse conjunto. |
| Estado final — R10 | `PRONTA_PARA_AGENDAR` somente com todos os exames liberados ou autorizados. Outros casos: `REVISAO_HUMANA`, explicando a ação necessária. |


**Recomendação para a evolução:** recalcular unidades e preparo quando autorizações liberarem mais exames, antes do encaminhamento para a agenda.

### 6.3. Entrada, saída e organização

**Decisões adotadas:** arquivos originais permanecem nos mesmos caminhos e sem alterações; adaptador de arquivos carrega CSVs e JSONs; motor recebe dados em memória; saída contém um JSON por solicitação; não haverá banco no mínimo proposto.

**Recomendação de nomeação:** `saida/S01.json` a `saida/S11.json`, com referência ao arquivo de entrada e a seu `id_externo`. Isso evita que S11 sobrescreva S03. Deduplicação persistente de solicitações é R7, do escopo completo, e não será apresentada como implementada no projeto inicial para o desafio.

Cada resultado deverá informar estado da solicitação, situação de cada exame e, quando aplicável, candidatos, motivos, ações humanas, unidades, jejum e valor particular. O esquema exato de campos ainda precisa ser revisado.

```text
README.md
PROPOSTA.md
pyproject.toml                         previsto na implementação
src/vitalis/
    __init__.py                       previsto na implementação
    __main__.py                       entrada do programa
    modelos.py                        estruturas do domínio
    regras.py                         regras determinísticas
    processamento.py                  composição do resultado
    adaptadores/
        __init__.py
        arquivos.py                   leitura e gravação
tests/
    test_identificacao.py
    test_regras.py
    test_unidades_preparo.py
    test_processamento.py
saida/
```

Os diretórios são criados nesta etapa; arquivos Python, configuração de pacote e testes serão escritos na implementação.

### 6.4. Testes e aceite planejados

**Obrigatório:** testes automatizados do mínimo e resultados para os onze arquivos fornecidos.

**Decisões adotadas para R1:** testar abreviações presentes no catálogo, nomes oficiais, maiúsculas/minúsculas, acentos, espaços extras, ambiguidades com candidatos preservados e exames desconhecidos. Repetição do mesmo código no índice não deve criar falsa ambiguidade.

**Recomendação de cobertura complementar:** testar particular com histórico recente, periodicidade abaixo/no/acima do limite, histórico de operadora diferente, regra do convênio atual, idade abaixo/no limite, exame sem registro de regra, interseção das unidades por cidade, maior jejum e impedimento de prontidão por qualquer pendência. Usar dados sintéticos separados dos originais para os casos não presentes nos anexos.


## 7. O que fica fora da primeira versão

**Decisão de escopo:** primeira versão significa o MVP local do teste.

- OCR, extração de fotos e LLM em execução.
- Recebimento ou envio real de WhatsApp.
- Serviço HTTP e interface de atendimento.
- Consulta de beneficiário, pedidos e acompanhamento real de autorização.
- Persistência em banco, idempotência entre reinícios e histórico completo de eventos.
- Automação de VivaCoop, AgendaFácil e operadoras menores.
- Integração LabSys; o extrato CSV é a entrada disponível.
- Agendamento parcial, confirmação de pagamento e regras novas não documentadas.
- Docker Compose e mensagens prontas por estado, que são extras opcionais.


## 8. Estratégia de evolução e dependências

| Sistema | Fato fornecido | Recomendação e dependência |
|---|---|---|
| SaúdeMais | API instável, assíncrona, 5 requisições/s, idempotência e cobrança por pedido criado | Consultar beneficiário antes de qualquer autorização; persistir identidade/protocolo; repetir `503` com a mesma chave; respeitar `Retry-After`; limitar conjuntamente consultas e pedidos; acompanhar sem bloquear outras solicitações. Homologação real depende de acesso e contrato. |
| VivaCoop | Portal com captcha e sem API | Criar tarefa humana de autorização. Não pressupor automação do captcha ou reaproveitamento das retentativas SaúdeMais. |
| LabSys | API REST existente; contrato de histórico não fornecido | Validar acesso, identidade do paciente, abrangência e atualização do histórico antes de estimar o conector real. Continuar com CSV no piloto técnico. |
| AgendaFácil | Sem API disponível; agendamentos realizados manualmente. | Desenvolver uma interface de agendamento assistido, centralizando dados dos pacientes, exames liberados e unidades compatíveis. Disponibilizar funções para copiar informações, registrar horários consultados no AgendaFácil e preparar mensagens de confirmação, reduzindo o trabalho manual. Paralelamente, avaliar com o fornecedor alternativas para uma integração automática futura.|
| WhatsApp | Canal majoritário, sem contrato técnico fornecido | Escolher provedor e validar permissões, formatos, custos e regras de envio antes da integração. |
| Operadoras menores | Atendidas, sem processo detalhado | Levantar regras e procedimento; manter intervenção humana até definir adaptadores viáveis. |

**Fato da API/simulador:** há `EM_ANALISE`, `AUTORIZADA`, `NEGADA` e `PENDENTE_DOCUMENTACAO`. Não existe rota documentada para complementar documentos. A pendência documental deve gerar ação humana; não se deve presumir que repetir consultas resolverá a falta de documento.

**Recomendação de proteção de dados:** antes de usar imagens reais, documentar origem, destino, fornecedores, acesso e retenção e submeter esse fluxo à encarregada. Esta proposta não presume aprovação para enviar pedidos médicos a um modelo externo. A análise jurídica e as políticas de retenção permanecem pendentes.

## 9. Estimativa inicial de implementação

### 9.1. Premissas e limites

Propomos uma implementação incremental, organizada em sete fases de duas semanas, totalizando **14 semanas de desenvolvimento inicial**.

O planejamento considera uma equipe multidisciplinar, a participação dos responsáveis da Vitalis na validação dos processos e a disponibilidade dos acessos necessários às integrações externas.

As estimativas são apresentadas em faixas de esforço mínimo e máximo, considerando as incertezas técnicas e operacionais envolvidas.

O objetivo é evoluir progressivamente o motor de regras para uma solução de atendimento automatizado, integrando autorizações, histórico de exames, comunicação pelo WhatsApp e interpretação de pedidos médicos por inteligência artificial.

A primeira versão operacional será supervisionada, permitindo validar os fluxos antes de ampliar a autonomia do sistema.

A integração com o AgendaFácil será inicialmente assistida por uma interface para os atendentes. A automação completa dos agendamentos e dos sistemas sem API dependerá de estudos de viabilidade e autorização dos respectivos fornecedores.

O prazo de 14 semanas representa uma **estimativa inicial para desenvolvimento e piloto supervisionado**, não uma garantia de implantação integral em produção. O cronograma poderá ser revisado conforme os resultados das avaliações e a disponibilidade dos sistemas externos.

### 9.2. Fases de implementação

| Fase | Período | Entregas previstas | Critério de validação |
| :--- | :--- | :--- | :--- |
| **1 — Motor de regras e levantamento técnico** | Semanas 1–2 | Identificação de exames, regras determinísticas, processamento por arquivos, testes e início do levantamento de documentos para IA. | Processamento correto das 11 solicitações e definição inicial dos critérios de avaliação dos modelos. |
| **2 — Backend, persistência e autorizações** | Semanas 3–4 | FastAPI, PostgreSQL, integração SaúdeMais, acompanhamento assíncrono, idempotência e tratamento de falhas. | Autorizações e estados corretamente processados e persistidos no ambiente de testes. |
| **3 — Histórico e painel inicial** | Semanas 5–6 | Investigação e integração do LabSys, caso haja acesso disponível; interface inicial para atendentes e fluxos assistidos para operadoras sem API. | Consulta ao histórico validada quando disponível; visualização de solicitações e pendências no painel. |
| **4 — WhatsApp e agendamento assistido** | Semanas 7–8 | Integração inicial com WhatsApp, mensagens estruturadas, acompanhamento de solicitações e recursos de apoio ao AgendaFácil. | Fluxo de comunicação e agendamento assistido testado em ambiente controlado. |
| **5 — Avaliação de OCR e modelos multimodais** | Semanas 9–10 | Preparação e revisão dos dados de avaliação, comparação de modelos e análise de precisão, latência e consumo computacional. | Identificação de uma abordagem adequada ou documentação das limitações encontradas. |
| **6 — Integração da IA com o sistema** | Semanas 11–12 | Integração da abordagem selecionada, validação pelo catálogo, tratamento de ambiguidades e encaminhamento para revisão humana. | Processamento integrado dos pedidos com mecanismos de validação e intervenção humana. |
| **7 — Testes integrados e piloto supervisionado** | Semanas 13–14 | Testes de ponta a ponta, ajustes, avaliação de desempenho, treinamento e execução de piloto controlado. | Validação dos fluxos com a equipe, análise de resultados e identificação dos ajustes necessários antes da produção. |

**Entregas incrementais:** cada fase deverá produzir funcionalidades testáveis e documentação atualizada, permitindo identificar riscos e corrigir decisões antes de avançar.

A implementação real da integração com o LabSys dependerá da disponibilidade de documentação e acesso à API. Caso esses requisitos não estejam disponíveis, a fase deverá registrar essa limitação e manter a validação com dados controlados.

### 9.3. Desenvolvimento e validação da inteligência artificial

A interpretação automática de pedidos médicos será tratada como uma das etapas de maior complexidade e incerteza do projeto.

Diferentemente das regras determinísticas, o desempenho dos modelos de IA depende das características dos documentos recebidos, especialmente pedidos manuscritos, abreviações médicas, imagens desfocadas e condições inadequadas de iluminação.

Por isso, o desenvolvimento dessa funcionalidade será distribuído ao longo do projeto.

**Etapas previstas:**

1. **Preparação dos dados:** selecionar pedidos representativos, organizar amostras autorizadas e produzir transcrições de referência revisadas.
2. **Avaliação inicial:** testar OCR especializado e modelos multimodais, identificando limitações e padrões de erro.
3. **Benchmark:** comparar qualidade de identificação, latência, consumo de memória, utilização de CPU/GPU e custo por solicitação.
4. **Seleção da abordagem:** escolher a solução com melhor equilíbrio entre qualidade, desempenho e custo operacional.
5. **Integração:** conectar a extração ao motor de regras, validando os exames identificados contra o catálogo.
6. **Validação operacional:** estabelecer critérios para revisão humana e acompanhar resultados durante o piloto.

A avaliação começará nas primeiras semanas, em paralelo ao desenvolvimento do motor de regras, com dedicação mais intensa nas fases 5 e 6.

**Critério de segurança:** o sistema não deverá liberar automaticamente exames cuja identificação apresente ambiguidades ou inconsistências relevantes. A confiança declarada pelo modelo, isoladamente, não será suficiente para validar uma identificação.

A aprovação da abordagem dependerá de métricas definidas com o laboratório, incluindo a taxa de identificação incorreta, a cobertura de processamento automático e a necessidade de intervenção humana.

Caso nenhum modelo apresente qualidade suficiente, a solução continuará permitindo a conferência assistida pelos atendentes, sem comprometer as validações determinísticas.

### 9.4. Tarefas e estimativas de esforço

As estimativas abaixo representam hipóteses iniciais de planejamento, em horas de trabalho. Consideram desenvolvimento, testes e validações, sem representar uma cotação comercial.

| Fase | Atividade | Perfil principal | Mín. (h) | Máx. (h) |
| :--- | :--- | :--- | ---: | ---: |
| 1 | Refinamento dos requisitos e critérios de aceite | Análise de processos | 8 | 12 |
| 1 | Modelagem e leitura de arquivos CSV/JSON | Backend | 10 | 16 |
| 1 | Motor de regras, validações e resultados | Backend | 16 | 26 |
| 1 | Testes automatizados e casos de fronteira | QA | 10 | 16 |
| 1 | Documentação e preparação da execução | Backend | 6 | 10 |
| 1 | Planejamento dos dados e avaliação de IA | IA/Visão Computacional | 10 | 16 |
| 1 | Conferência das regras com o laboratório | Referência da Vitalis | 4 | 8 |
| **Total fase 1** | | | **64** | **104** |
| 2 | FastAPI, modelos e validação de entradas | Backend | 12 | 20 |
| 2 | PostgreSQL, estrutura e persistência | Backend | 14 | 22 |
| 2 | Integração SaúdeMais e autorizações assíncronas | Backend | 24 | 38 |
| 2 | Testes de integração, falhas e idempotência | QA | 14 | 22 |
| 2 | Validação dos fluxos de autorização | Análise de processos | 6 | 10 |
| 2 | Avaliação preliminar de OCR/VLM | IA/Visão Computacional | 12 | 20 |
| 2 | Ambiente de testes e implantação | Backend | 8 | 12 |
| **Total fase 2** | | | **90** | **144** |
| 3 | Investigação e validação do contrato LabSys | Backend | 10 | 18 |
| 3 | Integração do histórico, condicionada ao acesso | Backend | 14 | 28 |
| 3 | API de suporte ao painel de atendimento | Backend | 14 | 22 |
| 3 | Interface inicial e visualização de pendências | Front-end | 24 | 40 |
| 3 | Testes do histórico e do painel | QA | 12 | 20 |
| 3 | Fluxos assistidos para operadoras | Análise de processos | 8 | 12 |
| 3 | Validação operacional | Referência da Vitalis | 6 | 10 |
| 3 | Avaliação inicial dos modelos e amostras | IA/Visão Computacional | 12 | 20 |
| **Total fase 3** | | | **100** | **170** |
| 4 | Integração inicial WhatsApp e webhooks | Backend | 16 | 28 |
| 4 | Gerenciamento de mensagens e estados | Backend | 16 | 26 |
| 4 | Recursos de agendamento assistido | Front-end | 20 | 34 |
| 4 | API de suporte às operações de agendamento | Backend | 10 | 16 |
| 4 | Testes de comunicação e fluxos assistidos | QA | 16 | 24 |
| 4 | Definição das mensagens e procedimentos | Análise de processos | 8 | 12 |
| 4 | Validação da jornada de atendimento | Referência da Vitalis | 6 | 10 |
| 4 | Continuidade da preparação e avaliação de IA | IA/Visão Computacional | 12 | 24 |
| **Total fase 4** | | | **104** | **174** |
| 5 | Preparação e revisão das amostras de avaliação | Referência da Vitalis | 16 | 28 |
| 5 | Pré-processamento e benchmark de OCR | IA/Visão Computacional | 22 | 32 |
| 5 | Benchmark de modelos multimodais | IA/Visão Computacional | 18 | 28 |
| 5 | Análise de métricas, erros e incerteza | IA/Visão Computacional | 8 | 16 |
| 5 | Conferência independente dos resultados | QA | 12 | 20 |
| 5 | Revisão de requisitos e proteção de dados | Análise de processos | 8 | 12 |
| **Total fase 5** | | | **84** | **136** |
| 6 | Implementação do módulo de extração | IA/Visão Computacional | 16 | 26 |
| 6 | Integração com o motor de regras | Backend | 18 | 30 |
| 6 | Validação de ambiguidades e encaminhamento humano | IA/Visão Computacional | 16 | 26 |
| 6 | Segurança, acesso e rastreabilidade | Backend | 12 | 20 |
| 6 | Interface de revisão das extrações | Front-end | 16 | 28 |
| 6 | Testes integrados e tratamento de erros | QA | 18 | 28 |
| 6 | Conferência das identificações | Referência da Vitalis | 12 | 20 |
| 6 | Avaliação de desempenho e custo de inferência | IA/Visão Computacional | 12 | 20 |
| **Total fase 6** | | | **120** | **198** |
| 7 | Testes de ponta a ponta, segurança e regressão | QA | 24 | 36 |
| 7 | Correções e estabilização do backend | Backend | 18 | 28 |
| 7 | Ajustes na interface operacional | Front-end | 8 | 16 |
| 7 | Avaliação de casos difíceis e ajustes de IA | IA/Visão Computacional | 16 | 24 |
| 7 | Preparação e critérios de aceite do piloto | Análise de processos | 10 | 16 |
| 7 | Treinamento e conferência supervisionada | Referência da Vitalis | 16 | 24 |
| 7 | Monitoramento e métricas operacionais | Backend | 10 | 16 |
| 7 | Documentação de operação e entrega | Backend | 6 | 10 |
| **Total fase 7** | | | **108** | **170** |
| **Total estimado** | | | **670** | **1.096** |

Os valores poderão ser revisados após a avaliação das integrações e dos modelos de IA. O esforço referente à integração LabSys pressupõe disponibilidade de documentação e acesso adequados; problemas adicionais poderão exigir replanejamento.

### 9.5. Equipe e dedicação

A equipe proposta combina profissionais de desenvolvimento, inteligência artificial, qualidade e análise de processos, além da participação da equipe da Vitalis.

| Perfil | Dedicação máxima estimada nos períodos de maior demanda | Esforço total estimado |
| :--- | :--- | ---: |
| Desenvolvimento backend Python | Até 100%, com apoio adicional de integração na fase 2 | 234–386 h |
| Desenvolvimento front-end | Até 50%, principalmente nas fases 3, 4 e 6 | 68–118 h |
| Engenharia de IA / Visão Computacional | Até 100% nas fases 5 e 6; dedicação parcial nas demais | 154–252 h |
| QA | Até 50% nos períodos de testes mais intensos | 106–166 h |
| Análise de processos | Até 20% por quinzena | 48–74 h |
| Referência operacional da Vitalis | Até 35% nas fases de validação mais intensas | 60–100 h |
| **Total** | | **670–1.096 h** |

Os percentuais representam capacidades máximas estimadas para cada período, não dedicação contínua durante as 14 semanas.

Na fase 2, o esforço máximo de backend ultrapassa a capacidade de uma pessoa em dedicação integral por uma quinzena. Nesse cenário, será necessário apoio técnico adicional de aproximadamente 12 horas ou replanejamento das atividades.

Uma mesma pessoa poderá acumular responsabilidades quando houver competência e disponibilidade, desde que a capacidade de cada fase seja respeitada.

A execução também deverá contar com supervisão técnica experiente e participação de profissionais habilitados da Vitalis na conferência das informações médicas.

### 9.6. Custos e manutenção

O esforço inicial estimado é de **670 a 1.096 horas de trabalho**, distribuídas ao longo das sete fases.

Como ainda não foram informados valores por hora, custos de infraestrutura, contratação de serviços externos ou orçamento disponível, não é possível estabelecer um custo financeiro definitivo.

O orçamento deverá considerar as tarifas de cada perfil profissional e os custos associados aos serviços utilizados.

**Principais custos operacionais previstos:**

- Hospedagem da aplicação e banco PostgreSQL.
- Armazenamento, backups e monitoramento.
- Integração com a plataforma WhatsApp.
- Processamento de OCR e modelos multimodais.
- Infraestrutura de CPU/GPU, conforme a abordagem de IA selecionada.
- Cobranças por solicitações de autorização, quando aplicáveis.
- Manutenção, suporte e atualização das integrações.

A decisão entre executar modelos localmente ou utilizar serviços externos deverá considerar desempenho, custo por documento, infraestrutura disponível e requisitos de segurança dos dados médicos.

A participação dos profissionais da Vitalis poderá ser considerada custo interno, separadamente das horas contratadas de desenvolvimento.

## 10. Riscos e acompanhamento dos resultados

A implementação da solução envolve dependências externas e desafios relacionados à qualidade dos dados, à confiabilidade das integrações e à interpretação de pedidos médicos por inteligência artificial.

Para reduzir esses riscos, propomos validações progressivas, testes automatizados e acompanhamento dos resultados em cada fase do projeto.

### 10.1. Principais riscos e estratégias de mitigação

| Risco | Possível impacto | Estratégia de mitigação |
| :--- | :--- | :--- |
| **Catálogo, regras ou histórico desatualizados** | Liberação indevida de exames ou bloqueios incorretos. | Centralizar as regras, manter seu versionamento e validar as informações com a equipe responsável. |
| **Falhas nas integrações com operadoras** | Atrasos, perda de informações ou solicitações de autorização duplicadas. | Implementar retentativas controladas, idempotência, persistência dos estados e acompanhamento de falhas. |
| **Limitações de integração com o LabSys** | Impossibilidade de consultar o histórico atualizado dos pacientes. | Validar antecipadamente o acesso à API, seus dados disponíveis e as condições de integração. |
| **Ausência de API no AgendaFácil e na VivaCoop** | Dependência de operações manuais em parte do atendimento. | Utilizar fluxos assistidos e uma interface que centralize as informações, enquanto alternativas de integração são avaliadas com os fornecedores. |
| **Erros na interpretação de pedidos médicos pela IA** | Identificação incorreta de exames e possíveis falhas nas solicitações. | Comparar modelos, validar resultados com o catálogo e encaminhar casos ambíguos ou inconsistentes para revisão humana. |
| **Desempenho insuficiente dos modelos de IA** | Aumento do tempo de atendimento, dos custos operacionais ou da necessidade de revisão. | Realizar benchmarks de qualidade, latência e consumo computacional antes de selecionar a abordagem. |
| **Tratamento inadequado de dados sensíveis** | Riscos à privacidade dos pacientes e à conformidade com a LGPD. | Aplicar controles de acesso, proteção dos dados, políticas de retenção e avaliação dos fornecedores envolvidos. |
| **Ampliação do escopo ou atraso nas integrações** | Comprometimento do cronograma e aumento do esforço necessário. | Estabelecer critérios de aceite por fase, identificar dependências antecipadamente e revisar as estimativas quando necessário. |

### 10.2. Indicadores de acompanhamento

Para avaliar os resultados da solução, recomendamos estabelecer indicadores antes do início da operação e acompanhá-los durante o piloto.

| Indicador | Objetivo da medição |
| :--- | :--- |
| **Tempo médio de primeira resposta** | Avaliar a redução do tempo de espera dos pacientes. |
| **Tempo até a liberação para agendamento** | Identificar ganhos nas etapas de validação e autorização. |
| **Taxa de solicitações automatizadas** | Medir a proporção de atendimentos processados sem intervenção humana. |
| **Taxa de revisão humana** | Acompanhar a quantidade e os motivos das solicitações que exigem atendimento manual. |
| **Precisão da identificação de exames** | Avaliar a qualidade do OCR/VLM, especialmente a ocorrência de identificações incorretas. |
| **Latência e custo por pedido** | Avaliar o desempenho computacional e o custo operacional da IA. |
| **Falhas e duplicidades nas integrações** | Verificar a confiabilidade das autorizações e da comunicação entre sistemas. |
| **Glosas por motivo e operadora** | Acompanhar a redução dos prejuízos associados às falhas que a solução busca prevenir. |

Esses indicadores deverão ser comparados a uma linha de base obtida antes da implantação. As metas quantitativas serão definidas em conjunto com a Vitalis após a validação dos dados operacionais.

Os valores de glosas informados pelo laboratório não devem ser interpretados como economia garantida. O impacto financeiro deverá ser acompanhado com a equipe de faturamento.

## 11. Pontos pendentes de validação

Embora a arquitetura e as etapas de desenvolvimento estejam definidas inicialmente, algumas decisões dependem de informações adicionais do laboratório, dos fornecedores e dos resultados das avaliações técnicas.

Esses pontos deverão ser esclarecidos ao longo das fases do projeto, respeitando suas dependências e evitando comprometer a confiabilidade da solução.

### 11.1. Validações operacionais e integrações

| Ponto a validar | Responsável envolvido | Impacto na solução |
| :--- | :--- | :--- |
| **Respostas às perguntas de levantamento** | Gestão e equipe operacional da Vitalis | Confirmar regras, processos de atendimento e prioridades de automação. |
| **Integração e abrangência do histórico LabSys** | Equipe responsável pelo LabSys e supervisão | Garantir acesso a informações atualizadas para validar a periodicidade dos exames. |
| **Processos das operadoras sem API** | Supervisão e operadoras | Definir procedimentos de autorização, acompanhamento e registro das decisões. |
| **Funcionamento do AgendaFácil** | Equipe de atendimento e fornecedor | Validar a consulta de horários, a confirmação dos agendamentos e as possibilidades futuras de integração. |
| **Integração com WhatsApp** | Gestão e responsáveis pela plataforma | Confirmar acessos, provedor, custos, permissões e funcionamento da comunicação automatizada. |
| **Critérios de revisão humana** | Supervisão e profissionais responsáveis | Definir quais situações exigem obrigatoriamente conferência dos atendentes. |
| **Qualidade e confiabilidade dos modelos de IA** | Engenharia de IA e profissionais da Vitalis | Estabelecer critérios de avaliação e condições para utilização dos modelos no atendimento. |
| **Tratamento e armazenamento de dados médicos** | Responsáveis por segurança, privacidade e gestão | Definir políticas de acesso, retenção, proteção e utilização dos dados dos pacientes. |

### 11.2. Definições técnicas do protótipo

Para o protótipo técnico do desafio, algumas situações não possuem comportamento totalmente especificado e precisam de decisões de implementação documentadas.

| Situação | Definição necessária |
| :--- | :--- |
| **Ausência de unidade compatível** | Definir como representar o resultado quando não houver unidades capazes de realizar os exames liberados. |
| **Dados de entrada inválidos ou incompletos** | Estabelecer como tratar campos ausentes, datas inconsistentes e solicitações sem exames. |
| **Exames repetidos dentro da mesma solicitação** | Definir como representar os itens e evitar duplicações indevidas no processamento ou nos valores. |
| **Solicitações com identificadores externos duplicados** | Definir o tratamento de reenvios com informações divergentes, como ocorre entre S03 e S11. |
| **Estrutura dos resultados JSON** | Padronizar os campos utilizados para apresentar exames, estados, bloqueios, pendências e orientações. |

Essas definições deverão preservar as regras obrigatórias estabelecidas no enunciado e ser acompanhadas de testes automatizados.

As premissas já adotadas para identificação por sinônimos, cálculo de periodicidade e utilização de arquivos no protótipo permanecerão documentadas nas respectivas seções técnicas.

### 11.3. Condições para implantação

A conclusão das fases de desenvolvimento não implica, por si só, que a solução esteja pronta para operação autônoma.

Antes da utilização em produção, deverão ser validados:

- O funcionamento das integrações necessárias ao atendimento real.
- A confiabilidade das informações utilizadas pelo motor de regras.
- A qualidade da interpretação dos pedidos médicos nos cenários previstos.
- Os mecanismos de segurança, rastreabilidade e proteção dos dados dos pacientes.
- Os procedimentos de revisão humana e recuperação diante de falhas.
- A aceitação dos fluxos pela equipe operacional da Vitalis.

**Ao final das 14 semanas, a entrega prevista é um piloto supervisionado**, sujeito aos resultados dos testes e à disponibilidade das integrações externas.

A ampliação da automação ocorrerá progressivamente, conforme os componentes demonstrarem confiabilidade e forem aprovados para utilização operacional.
