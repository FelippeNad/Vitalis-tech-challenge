# Vitalis — protótipo técnico Bluelephant

Motor determinístico em Python que lê os quatro CSVs e as 11 solicitações fornecidas, aplica R1, R2, R3, R4, R9 e R10 e grava um JSON por arquivo em `saida/`. A execução principal funciona localmente, sem chaves de API, serviços externos ou banco de dados. Há também um **modo opcional de processamento integrado com o simulador SaúdeMais**, sem alterar a execução original. A arquitetura e as decisões estão em [PROPOSTA.md](PROPOSTA.md), preservada integralmente.

## Instalação

Requer Python 3.11 ou superior. Execute os comandos na raiz do projeto. No PowerShell, sem necessidade de ativar o ambiente:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -e ".[test,saudemais]"
```

Em Linux/macOS:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[test,saudemais]'
```

O **motor determinístico** usa somente a biblioteca padrão. Para instalar apenas o motor, sem extras, use `pip install -e .` dentro do ambiente virtual. O extra `test` instala pytest e o extra `saudemais` instala HTTPX. **Para executar a suíte completa de testes**, instale ambos os extras como nos comandos acima, pois os testes da integração importam o adaptador HTTPX (embora não façam requisições reais). A instalação requer acesso ao índice de pacotes; a execução do motor local e os testes automatizados não dependem de a API estar disponível. O modo integrado consulta o simulador pela rede local. Ambiente confirmado pelo autor: Windows, Python 3.14.7.

## Execução

```powershell
.venv/Scripts/python.exe -m vitalis
```

O comando lê `material/` e grava `saida/S01.json` até `saida/S11.json`. Caminhos alternativos são relativos ao diretório de execução:

```powershell
.venv/Scripts/python.exe -m vitalis --material material --saida saida
```

Em Linux/macOS, substitua `.venv/Scripts/python.exe` por `.venv/bin/python`. O comando `vitalis`, instalado no ambiente virtual, oferece as mesmas opções.

No modo local, a nomeação usa o **nome do arquivo de entrada**, preservando `arquivo_entrada` e `id_externo` no resultado. S03 e S11 geram arquivos distintos, embora ambos venham `do mesmo whatsapp e da mesma pessoa`. Cada entrada é avaliada independentemente; isso não implementa a idempotência persistente de R7. Reexecutar atualiza os resultados de mesmo nome, com conteúdo determinístico. Arquivos antigos de outros nomes não são removidos automaticamente.

Código de saída `0`: lote processado, inclusive revisões humanas previstas nas regras. Código `1`: erro técnico, referência inválida, solicitação inválida ou falha técnica de integração no modo opcional. Uma entrada JSON inválida gera seu próprio resultado de revisão e não interrompe as seguintes. Falhas nos CSVs ou ausência de solicitações interrompem o lote, sem inventar referências; falhas de gravação também encerram a execução com erro.

## Integração opcional com SaúdeMais

A CLI tem **dois modos separados**:

| Comando | Saída | Precisa do simulador? |
|---|---|---|
| `python -m vitalis` | `saida/S01.json` a `S11.json` | Não |
| `python -m vitalis --integrar-saudemais` | `saida_integracao/S01.json` a `S11.json` | Sim |

O motor aplica primeiro as mesmas regras locais em ambos os modos. Com `--integrar-saudemais`, o orquestrador também consulta o beneficiário, solicita a autorização para cada exame elegível da SaúdeMais e acompanha cada protocolo por até quatro consultas, com pequenas esperas. O adaptador HTTPX chama `GET /beneficiarios/{carteirinha}`, `POST /autorizacoes` e `GET /autorizacoes/{protocolo}`. As decisões `AUTORIZADA` (com senha) podem liberar o exame correspondente; `NEGADA`, `PENDENTE_DOCUMENTACAO` e `EM_ANALISE` não liberam. Unidades e jejum são recalculados após cada autorização; R10 permanece exigindo todos os exames liberados e ausência de pendências para `PRONTA_PARA_AGENDAR`.

**Como executar no Windows (PowerShell):**

Terminal 1, na raiz do projeto, mantenha o simulador aberto:

```powershell
python simulador-operadora/servidor.py
```

Terminal 2, com `.venv` ativo, instale os extras e execute:

```powershell
python -m pip install -e ".[test,saudemais]"
python -m vitalis --integrar-saudemais
```

Para mudar os caminhos: `python -m vitalis --integrar-saudemais --material material --saida saida_integracao`. Os 11 JSONs em `saida/` permanecem inalterados. Os resultados opcionais incluem `integracao_saudemais.autorizacoes`, com protocolo, estado, chave de idempotência e, quando disponível, senha. Quando a operadora está fora do ar, o lote tenta gravar os 11 resultados, registra uma `FALHA_INTEGRACAO_SAUDEMAIS`, não libera os exames afetados e retorna código de saída `1`.

**Reenvio de solicitação:** no mesmo lote, `S11.json` repete `id_externo` de `S03.json`. Para evitar cobranças extras, o modo integrado **não cria novas autorizações para S11**: seu JSON aponta para `S03.json` em `integracao_saudemais.duplicado_de_arquivo` e permanece em revisão. Essa proteção é local ao lote e não substitui a persistência requerida para implementar R7 integralmente.

**Chaves e controle de erros:** as `Idempotency-Key` são derivadas de dados estáveis da entrada e do exame; reexecutar com o mesmo arquivo e os mesmos dados reaproveita a mesma autorização **enquanto o simulador mantiver seu estado**. O cliente controla conservadoramente a frequência, respeita `Retry-After` em `429` e tenta novamente em `503` usando a mesma chave. A operadora simulada guarda tudo em memória: se for reiniciada, os protocolos e o histórico de chaves desaparecem. Antes da primeira demonstração integrada, é aconselhável **reiniciar o simulador** para não misturar autorizações criadas manualmente com as chaves do processamento automático.

**Exemplo de resultado:** com o simulador original, a S03 pode passar a `PRONTA_PARA_AGENDAR` após USG-ABD e VITD serem autorizados; a S02 recebe negativa para RM-JOELHO no plano ESSENCIAL; a S04 não envia autorizações porque o beneficiário está suspenso; a S06 recebe `PENDENTE_DOCUMENTACAO` para TC-CRANIO porque a indicação clínica está vazia; a S11 é identificada como reenvio. Os estados dependem das respostas reais da API e podem permanecer `EM_ANALISE` durante o prazo de acompanhamento.

**Limitações:** acompanhamento síncrono e sequencial, sem fila de tarefas, banco de dados ou persistência de protocolos entre reinícios. A identificação de reenvios ocorre apenas dentro do lote em andamento; executar um arquivo isoladamente não encontra duplicatas de execuções anteriores. As chaves determinísticas dependem dos dados e do nome do arquivo, e não impedem reenvios após um reset do servidor. O modo integrado é uma demonstração opcional, não uma implementação completa de R5–R8 nem um serviço de agendamento.

## Testes

```powershell
.venv/Scripts/python.exe -m pytest -q
```

Na versão integrada, a última execução informada em Windows (Python 3.14.7) apresentou **86 testes aprovados, sem falhas, em 0,56 s**. O modo `--integrar-saudemais` também foi executado com o simulador ativo e gravou os 11 JSONs em `saida_integracao/`. Os testes automatizados usam funções simuladas para as chamadas à operadora: não é necessário subir o servidor para executá-los.

Os testes usam os anexos em leitura e criam os cenários sintéticos em memória ou em pastas temporárias. Cobrem identificação por todos os nomes/sinônimos, normalização, desconhecidos, ambiguidades, particular, idade, periodicidade com e sem autorização, histórico de outra operadora, regra do convênio atual, limites exatos, virada de ano, unidades por cidade, jejum máximo, impedimentos, preços decimais, itens repetidos, entradas inválidas, CLI, preservação dos insumos e os onze resultados esperados. Uma segunda execução é comparada byte a byte para verificar determinismo. `tests/test_orquestracao.py` e `tests/test_lote_integracao.py` cobrem o fluxo de integração com funções simuladas, sem precisar abrir o servidor.

## Organização

| Arquivo | Responsabilidade |
|---|---|
| `src/vitalis/modelos.py` | Estruturas do domínio com dataclasses e estados dos exames |
| `src/vitalis/adaptadores/arquivos.py` | Leitura e validação de CSV/JSON e gravação UTF-8 |
| `src/vitalis/regras.py` | Normalização, índice de candidatos, elegibilidade, unidades e preparo; funções sem efeitos externos |
| `src/vitalis/processamento.py` | Composição do estado final, orçamento, motivos e ações humanas |
| `src/vitalis/__main__.py` | CLI: lote determinístico padrão e modo opcional `--integrar-saudemais` |
| `src/vitalis/adaptadores/saudemais.py` | Cliente HTTPX para beneficiários e autorizações SaúdeMais (opcional) |
| `src/vitalis/orquestracao/autorizacoes.py` | Coordenação dos exames SaúdeMais, estado das autorizações e consolidação dos JSONs |
| `tests/` | Testes unitários, de processamento completo e da orquestração com pytest |
| `saida/` | Resultados das 11 entradas originais |
| `saida_integracao/` | Resultados opcionais com decisões da API (gerados ao executar o modo integrado) |

## Regras e decisões técnicas

- **R1:** correspondência exata após normalizar caixa, acentos e sequências de espaços. Pontuação é preservada. Nomes oficiais e sinônimos alimentam um índice em memória de termo para códigos distintos. Zero candidatos: `NAO_IDENTIFICADO`; mais de um: `AMBIGUO`, com candidatos preservados e ordenados. O texto original permanece no resultado. Não há correção aproximada ou escolha automática de candidato.
- **R2:** `PARTICULAR` ignora todas as regras de operadora e dispensa autorização. Valores são somados com `Decimal` e serializados como strings de duas casas, em BRL. R9 e R10 continuam aplicáveis. Nenhuma confirmação de pagamento é exigida pelo protótipo.
- **R3:** usa `data_solicitacao`, conforme a premissa da proposta, e a regra do convênio atual. Procura o histórico do mesmo paciente e código, incluindo atendimentos particulares e outras operadoras. Considera a realização mais recente até a data de referência; registros posteriores não são exames anteriores e são desconsiderados. Intervalo menor que o mínimo bloqueia; igualdade permite prosseguir. O resultado bloqueado informa as datas e o intervalo. Essa interpretação temporal ainda precisa de validação operacional.
- **R4:** usa a idade informada; abaixo do mínimo bloqueia, igualdade permite prosseguir. Se idade e periodicidade bloquearem simultaneamente, o estado principal é `BLOQUEADO_IDADE` e ambos os motivos são registrados. Os bloqueios são avaliados antes da autorização.
- **Regra ausente:** sem registro da dupla operadora/exame, não há limites nem autorização exigida, conforme o enunciado; inclusive para operadoras sem registros no CSV.
- **R9:** calcula a interseção das unidades da cidade que realizam todos os exames **liberados** e o maior jejum desse conjunto. Cidade também é normalizada. Sem liberados, unidades são `[]` e jejum é `null`; jejum `0` significa preparo calculado sem jejum. `exames_liberados` explicita o conjunto usado. Exames aguardando autorização não entram nesse cálculo. No fluxo opcional, o orquestrador recalcula unidades e jejum após incorporar uma autorização, sem mudar as regras do lote.
- **R10:** exame elegível que exige autorização fica `AGUARDANDO_AUTORIZACAO`, em qualquer operadora. `PRONTA_PARA_AGENDAR` exige todos os itens liberados e nenhuma pendência. **A CLI padrão não solicita autorizações**; com `--integrar-saudemais`, o orquestrador solicita e acompanha os exames elegíveis da SaúdeMais, um por vez, e mantém bloqueadas as pendências restantes. As demais solicitações ficam em `REVISAO_HUMANA`, com motivo e ação para cada impedimento; não há agendamento parcial.

Os pontos em aberto da seção 11.2 da proposta foram resolvidos para o protótipo da seguinte forma, sem alterar as regras obrigatórias:

- **Sem unidade compatível:** mantém os estados individuais, registra `SEM_UNIDADE_COMPATIVEL` e exige revisão. Não troca a cidade nem libera agendamento sem unidade.
- **Entradas inválidas:** valida os campos consumidos pelo motor, seus tipos, datas ISO e valores não negativos. Lista vazia, campo obrigatório ausente ou JSON malformado produz `REVISAO_HUMANA` com `DADOS_INVALIDOS`, sem avaliar parcialmente os exames. Não confere campos sem uso no mínimo, como CRM, carteirinha, indicação clínica e data do pedido médico.
- **Referências inválidas:** cabeçalhos incorretos, códigos duplicados, regras duplicadas, referências a exames inexistentes e valores inválidos interrompem o lote. Não são tratados como ausência legítima de regra.
- **Mesmo exame repetido na solicitação:** preserva cada item e referencia o primeiro em `duplicado_de` (índices a partir de 1). O preço soma cada código identificado uma única vez. A repetição gera pendência para conferir a intenção, sem presumir quantidade de realizações.
- **Orçamento com exames desconhecidos/ambíguos:** `valor_total_particular` é `null`, pois não há total completo. `subtotal_identificado_particular` mostra apenas os códigos identificados. Não atribui preço zero a um exame desconhecido.
- **Identificador externo repetido:** o modo local processa S03 e S11 independentemente, sem sobrescrita. No modo integrado, S11 é marcada como reenvio de S03 e não emite novos POSTs; isso é uma proteção dentro de uma execução, não deduplicação persistente.


## Formato de saída

Cada JSON informa origem, identificador externo, data de referência, paciente, cidade, operadora e `estado_final`. `exames` preserva a ordem dos itens, o texto original, candidatos, identificação, estado, preço particular quando aplicável e motivos. `pendencias` reúne códigos, explicações, ações humanas, detalhes e o índice do exame quando aplicável. `unidades_compativeis` e `jejum_horas` referem-se exclusivamente a `exames_liberados`; sua presença em uma solicitação em revisão não libera agendamento. `erro_entrada` aparece somente em solicitações inválidas.

## Resultados conferidos

### Modo determinístico (`saida/`)

| Entrada | Estado final | Motivo principal ou resultado |
|---|---|---|
| S01 | `PRONTA_PARA_AGENDAR` | HEMO, GLI e TSH liberados; U01/U02/U03; jejum de 8 h |
| S02 | `REVISAO_HUMANA` | RM-JOELHO aguarda autorização |
| S03 | `REVISAO_HUMANA` | USG-ABD e VITD aguardam autorização; PERFIL-LIP liberado em U04, com jejum de 12 h |
| S04 | `REVISAO_HUMANA` | TC-CRANIO aguarda autorização |
| S05 | `REVISAO_HUMANA` | HBA1C realizado há 49 dias, mínimo de 90; FERR liberado |
| S06 | `REVISAO_HUMANA` | TC-CRANIO aguarda autorização |
| S07 | `REVISAO_HUMANA` | PSA aguarda autorização VivaCoop |
| S08 | `REVISAO_HUMANA` | Colesterol ambíguo entre COL-T e PERFIL-LIP |
| S09 | `PRONTA_PARA_AGENDAR` | Particular: R$ 162,00; U01/U02/U03; jejum de 0 h |
| S10 | `REVISAO_HUMANA` | PSA bloqueado por idade; USG-ABD aguarda autorização; eletrocardiograma não identificado |
| S11 | `REVISAO_HUMANA` | Mesmo resultado de exames de S03, preservado em arquivo próprio |

Total do **modo determinístico**: **11 arquivos, 2 solicitações prontas e 9 para revisão humana**, sem solicitações sem resultado. As pendências de negócio são resultados esperados, não falhas de execução.

### Modo integrado (`saida_integracao/`)

Na execução de validação com o simulador ativo, foram gerados **11 arquivos: 3 prontos e 8 em revisão humana**. O mesmo total foi observado na execução informada no Windows. O resultado abaixo descreve o cenário do simulador; protocolos, senhas e situações ainda em análise podem variar conforme o estado do servidor.

| Entrada | Estado final | Justificativa no modo integrado |
|---|---|---|
| S01 | `PRONTA_PARA_AGENDAR` | Exames já liberados pelo motor local |
| S02 | `REVISAO_HUMANA` | SaúdeMais respondeu `NEGADA` para RM-JOELHO |
| S03 | `PRONTA_PARA_AGENDAR` | SaúdeMais autorizou USG-ABD e VITD; PERFIL-LIP já estava liberado |
| S04 | `REVISAO_HUMANA` | Beneficiário suspenso; nenhuma autorização solicitada |
| S05 | `REVISAO_HUMANA` | HBA1C bloqueado por periodicidade (49 dias para mínimo de 90) |
| S06 | `REVISAO_HUMANA` | TC-CRANIO retornou `PENDENTE_DOCUMENTACAO` porque a indicação clínica está vazia |
| S07 | `REVISAO_HUMANA` | PSA precisa de autorização VivaCoop, sem integração neste protótipo |
| S08 | `REVISAO_HUMANA` | “Colesterol” é ambíguo entre COL-T e PERFIL-LIP |
| S09 | `PRONTA_PARA_AGENDAR` | Atendimento particular, sem autorização de operadora |
| S10 | `REVISAO_HUMANA` | USG-ABD autorizado, mas PSA bloqueado por idade e ECG não identificado |
| S11 | `REVISAO_HUMANA` | Identificado como reenvio de S03 no mesmo lote, sem novos pedidos à operadora |

O JSON integrado registra os detalhes da API em `integracao_saudemais`, inclusive autorizações, decisões e eventuais falhas técnicas. Um exame autorizado isoladamente não torna a solicitação pronta quando os demais permanecem bloqueados ou pendentes.

## Limitações e escopo excluído

O mínimo obrigatório foi implementado no motor local. A integração opcional demonstra partes de R5 e R6 (beneficiário, múltiplos pedidos sequenciais, acompanhamento e consolidação) e proteção **parcial** contra duplicidade de R7 (chaves estáveis e reenvio no mesmo lote). R5–R7 não são integralmente implementadas devido à ausência de persistência durável, processamento em segundo plano, fila e recuperação após reinícios. R8 (VivaCoop), R11, serviço HTTP próprio/FastAPI, banco, eventos, interface, OCR/LLM, WhatsApp, LabSys em tempo real, agendamento, Docker e demais extras não foram implementados. Não há agendamento efetivo, nem fluxo completo de reprocessamento ou atendimento humano. O modo local continua usando exclusivamente as referências fornecidas; o modo integrado consulta a situação do beneficiário e as decisões do simulador em tempo de execução.

## Como usei IA

Durante o desenvolvimento deste desafio, utilizei o **ChatGPT e o Codex como ferramentas de apoio**. O ChatGPT me auxiliou na interpretação dos requisitos, na discussão das decisões de arquitetura e na estruturação da proposta. Já o Codex foi utilizado para apoiar a implementação do motor de regras em Python, a criação dos testes automatizados e a documentação do projeto.

As decisões de escopo e as regras de negócio foram baseadas no enunciado e nos dados fornecidos. Também utilizei os testes automatizados e a análise dos resultados das 11 solicitações para verificar o comportamento da solução e identificar possíveis inconsistências.

A IA foi utilizada como ferramenta de desenvolvimento, **não como parte da execução do sistema**. O motor obrigatório funciona de maneira determinística, aplicando regras implementadas em Python, sem depender de LLMs, OCR ou serviços externos. A integração opcional utiliza chamadas HTTP convencionais ao simulador SaúdeMais; não utiliza IA em tempo de execução.
