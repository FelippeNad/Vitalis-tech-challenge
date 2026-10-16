# Vitalis — protótipo técnico Bluelephant

Motor determinístico em Python que lê os quatro CSVs e as 11 solicitações fornecidas, aplica R1, R2, R3, R4, R9 e R10 e grava um JSON por arquivo em `saida/`. Funciona localmente, sem chaves de API, serviços externos ou banco de dados. A arquitetura e as decisões estão em [PROPOSTA.md](PROPOSTA.md), preservada integralmente.

## Instalação

Requer Python 3.11 ou superior. Execute os comandos na raiz do projeto. No PowerShell, sem necessidade de ativar o ambiente:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -e ".[test]"
```

Em Linux/macOS:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[test]'
```

O programa usa somente a biblioteca padrão. O extra `test` instala pytest e suas dependências; a instalação precisa acessar o índice de pacotes. Para instalar somente o programa, use `pip install -e .` no ambiente virtual. Execução e testes não acessam a rede. Ambiente efetivamente validado: Windows, Python 3.14.7 e pytest 9.1.1; os demais ambientes não foram executados nesta entrega.

## Execução

```powershell
.venv/Scripts/python.exe -m vitalis
```

O comando lê `material/` e grava `saida/S01.json` até `saida/S11.json`. Caminhos alternativos são relativos ao diretório de execução:

```powershell
.venv/Scripts/python.exe -m vitalis --material material --saida saida
```

Em Linux/macOS, substitua `.venv/Scripts/python.exe` por `.venv/bin/python`. O comando `vitalis`, instalado no ambiente virtual, oferece as mesmas opções.

A nomeação usa o **nome do arquivo de entrada**, preservando `arquivo_entrada` e `id_externo` no resultado. S03 e S11 geram arquivos distintos, embora ambos tenham `WPP-0003`. Cada entrada é avaliada independentemente; isso não implementa a idempotência persistente de R7. Reexecutar atualiza os resultados de mesmo nome, com conteúdo determinístico. Arquivos antigos de outros nomes não são removidos automaticamente.

Código de saída `0`: lote processado, inclusive revisões humanas previstas nas regras. Código `1`: erro técnico, referência inválida ou solicitação inválida. Uma entrada JSON inválida gera seu próprio resultado de revisão e não interrompe as seguintes. Falhas nos CSVs ou ausência de solicitações interrompem o lote, sem inventar referências; falhas de gravação também encerram a execução com erro.

## Testes

```powershell
.venv/Scripts/python.exe -m pytest -q
```

Validação final executada: **78 testes passaram, sem falhas**.

Os testes usam os anexos em leitura e criam os cenários sintéticos em memória ou em pastas temporárias. Cobrem identificação por todos os nomes/sinônimos, normalização, desconhecidos, ambiguidades, particular, idade, periodicidade com e sem autorização, histórico de outra operadora, regra do convênio atual, limites exatos, virada de ano, unidades por cidade, jejum máximo, impedimentos, preços decimais, itens repetidos, entradas inválidas, CLI, preservação dos insumos e os onze resultados esperados. Uma segunda execução é comparada byte a byte para verificar determinismo.

## Organização

| Arquivo | Responsabilidade |
|---|---|
| `src/vitalis/modelos.py` | Estruturas do domínio com dataclasses e estados dos exames |
| `src/vitalis/adaptadores/arquivos.py` | Leitura e validação de CSV/JSON e gravação UTF-8 |
| `src/vitalis/regras.py` | Normalização, índice de candidatos, elegibilidade, unidades e preparo; funções sem efeitos externos |
| `src/vitalis/processamento.py` | Composição do estado final, orçamento, motivos e ações humanas |
| `src/vitalis/__main__.py` | CLI e orquestração do lote, ordenado pelo nome dos arquivos |
| `tests/` | Testes unitários e de processamento completo com pytest |
| `saida/` | Resultados das 11 entradas originais |

## Regras e decisões técnicas

- **R1:** correspondência exata após normalizar caixa, acentos e sequências de espaços. Pontuação é preservada. Nomes oficiais e sinônimos alimentam um índice em memória de termo para códigos distintos. Zero candidatos: `NAO_IDENTIFICADO`; mais de um: `AMBIGUO`, com candidatos preservados e ordenados. O texto original permanece no resultado. Não há correção aproximada ou escolha automática de candidato.
- **R2:** `PARTICULAR` ignora todas as regras de operadora e dispensa autorização. Valores são somados com `Decimal` e serializados como strings de duas casas, em BRL. R9 e R10 continuam aplicáveis. Nenhuma confirmação de pagamento é exigida pelo protótipo.
- **R3:** usa `data_solicitacao`, conforme a premissa da proposta, e a regra do convênio atual. Procura o histórico do mesmo paciente e código, incluindo atendimentos particulares e outras operadoras. Considera a realização mais recente até a data de referência; registros posteriores não são exames anteriores e são desconsiderados. Intervalo menor que o mínimo bloqueia; igualdade permite prosseguir. O resultado bloqueado informa as datas e o intervalo. Essa interpretação temporal ainda precisa de validação operacional.
- **R4:** usa a idade informada; abaixo do mínimo bloqueia, igualdade permite prosseguir. Se idade e periodicidade bloquearem simultaneamente, o estado principal é `BLOQUEADO_IDADE` e ambos os motivos são registrados. Os bloqueios são avaliados antes da autorização.
- **Regra ausente:** sem registro da dupla operadora/exame, não há limites nem autorização exigida, conforme o enunciado; inclusive para operadoras sem registros no CSV.
- **R9:** calcula a interseção das unidades da cidade que realizam todos os exames **liberados** e o maior jejum desse conjunto. Cidade também é normalizada. Sem liberados, unidades são `[]` e jejum é `null`; jejum `0` significa preparo calculado sem jejum. `exames_liberados` explicita o conjunto usado. Exames aguardando autorização não entram nesse cálculo; será necessário recalcular ao autorizá-los numa evolução.
- **R10:** exame elegível que exige autorização fica `AGUARDANDO_AUTORIZACAO`, em qualquer operadora. `PRONTA_PARA_AGENDAR` exige todos os itens liberados e nenhuma pendência. O protótipo não produz autorizações. As demais solicitações ficam em `REVISAO_HUMANA`, com motivo e ação para cada impedimento; não há agendamento parcial.

Os pontos em aberto da seção 11.2 da proposta foram resolvidos para o protótipo da seguinte forma, sem alterar as regras obrigatórias:

- **Sem unidade compatível:** mantém os estados individuais, registra `SEM_UNIDADE_COMPATIVEL` e exige revisão. Não troca a cidade nem libera agendamento sem unidade.
- **Entradas inválidas:** valida os campos consumidos pelo motor, seus tipos, datas ISO e valores não negativos. Lista vazia, campo obrigatório ausente ou JSON malformado produz `REVISAO_HUMANA` com `DADOS_INVALIDOS`, sem avaliar parcialmente os exames. Não confere campos sem uso no mínimo, como CRM, carteirinha, indicação clínica e data do pedido médico.
- **Referências inválidas:** cabeçalhos incorretos, códigos duplicados, regras duplicadas, referências a exames inexistentes e valores inválidos interrompem o lote. Não são tratados como ausência legítima de regra.
- **Mesmo exame repetido na solicitação:** preserva cada item e referencia o primeiro em `duplicado_de` (índices a partir de 1). O preço soma cada código identificado uma única vez. A repetição gera pendência para conferir a intenção, sem presumir quantidade de realizações.
- **Orçamento com exames desconhecidos/ambíguos:** `valor_total_particular` é `null`, pois não há total completo. `subtotal_identificado_particular` mostra apenas os códigos identificados. Não atribui preço zero a um exame desconhecido.
- **Identificador externo repetido:** processa os dois arquivos sem sobrescrita entre eles; não compara metadados nem escolhe uma solicitação original.

Não foi identificada divergência entre a seção 6 da proposta e os requisitos obrigatórios do enunciado.

## Formato de saída

Cada JSON informa origem, identificador externo, data de referência, paciente, cidade, operadora e `estado_final`. `exames` preserva a ordem dos itens, o texto original, candidatos, identificação, estado, preço particular quando aplicável e motivos. `pendencias` reúne códigos, explicações, ações humanas, detalhes e o índice do exame quando aplicável. `unidades_compativeis` e `jejum_horas` referem-se exclusivamente a `exames_liberados`; sua presença em uma solicitação em revisão não libera agendamento. `erro_entrada` aparece somente em solicitações inválidas.

## Resultados conferidos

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

Total: **11 arquivos, 2 solicitações prontas e 9 para revisão humana**, sem solicitações sem resultado. As pendências de negócio são resultados esperados e não falhas de execução.

## Limitações e escopo excluído

O mínimo obrigatório foi implementado. R5–R8 e R11, serviço HTTP, consulta de beneficiário, integrações com operadoras, idempotência persistente, banco, eventos, interface, OCR/LLM, WhatsApp, LabSys em tempo real, agenda, Docker e demais extras ficaram fora para concentrar a entrega nas regras locais e nos testes. Não há agendamento efetivo nem fluxo de alteração manual/reprocessamento de autorizações. Os resultados refletem exclusivamente os dados fornecidos; não verificam elegibilidade do beneficiário, validade da carteirinha ou atualização do extrato de histórico.

`ENUNCIADO.md`, `PROPOSTA.md`, `perguntas_vitalis.md`, `material/` e `simulador-operadora/` foram preservados. A execução recusa diretórios de saída sobrepostos à pasta de material.

## Como usei IA

O assistente Codex foi usado na análise dos anexos, na elaboração inicial da proposta e, nesta implementação, na escrita do motor modular, adaptadores, CLI, testes e documentação. O responsável pelo projeto definiu o escopo e aprovou previamente as decisões da proposta, além de exigir sua preservação integral. Não foi declarada uma revisão humana do código que ainda não ocorreu.

Durante esta implementação, o assistente conferiu as saídas contra as regras e os anexos, acrescentou testes para fronteiras e entradas inválidas e verificou os hashes dos originais. As decisões antes não especificadas estão registradas acima para revisão do responsável. A IA auxilia o desenvolvimento; o programa entregue decide por código determinístico, sem LLM, OCR, credenciais ou chamadas externas. Antes da entrega e da conversa técnica, o responsável deve revisar e compreender o código e confirmar esta descrição do uso de IA.
