# Teste técnico · Desenvolvedor(a) Júnior · Bluelephant

## Antes de começar

A Bluelephant constrói agentes de IA e software sob medida que executam processos inteiros dentro dos sistemas que o cliente já usa. O nosso dia a dia é sempre parecido: um cliente chega com um problema, a gente entende o processo, propõe uma solução, estima quanto custa e quanto tempo leva, e constrói primeiro a parte mais arriscada.

Este teste é uma versão menor desse dia a dia, com um problema de verdade complexo. Não existe resposta única certa e ninguém espera que você resolva tudo. A gente quer ver como você pensa, como decide, como escreve código e como explica as suas escolhas.

Alguns princípios nossos que valem para o teste:

- Todo projeto começa pelo processo, não pela ferramenta.
- Não automatizamos processo quebrado. Arrumamos antes.
- Todo sistema tem um ponto definido onde uma pessoa entra.
- Às vezes a melhor recomendação é não construir uma parte.
- Nunca inventamos número. Se precisar supor algo, escreva que é uma suposição.

## Prazo

**4 dias corridos** a partir do recebimento. Organize o seu tempo como quiser.

## O que entregar

São só **duas coisas obrigatórias**. O resto é opcional e conta a favor, mas **um mínimo bem feito vale mais que muita coisa pela metade**.

| | Obrigatório | Opcional |
|---|---|---|
| **Documento da proposta** | Um arquivo (Markdown ou PDF) com os itens marcados como obrigatórios nas partes 1 a 3: o processo de hoje, perguntas para o cliente, o desenho da arquitetura, onde entra IA, regra e pessoa, o que fica fora, e a estimativa | Os demais itens das partes 1 a 3 |
| **Código** | O **escopo mínimo** da parte 4: um programa que roda, aplica as regras locais às 11 solicitações e tem testes | O **escopo completo** da parte 4 (serviço HTTP e integração com a operadora) e os extras |

No README, diga o que você fez, o que ficou de fora e por quê.

## O caso

Leia `material/mensagem-do-cliente.md`. É o e-mail que o Laboratório Vitalis (empresa fictícia) mandou depois de uma primeira conversa. Os anexos estão nas pastas `material/` e `simulador-operadora/`:

| Arquivo | O que é |
|---|---|
| `material/mensagem-do-cliente.md` | O problema, nas palavras do cliente |
| `material/solicitacoes/S01.json` a `S11.json` | Solicitações de exame da semana passada, já transcritas do pedido médico |
| `material/exames.csv` | Exames, código TUSS, sinônimos, tipo, jejum e preço particular |
| `material/unidades.csv` | Unidades e o que cada uma faz |
| `material/regras_operadoras.csv` | O que exige autorização, periodicidade mínima e idade mínima por operadora. Exame que não aparece para uma operadora não exige autorização e não tem limite |
| `material/historico_exames.csv` | Extrato do histórico de exames dos pacientes (vem do LabSys) |
| `simulador-operadora/servidor.py` | Simulador da API de autorização da SaúdeMais (só para o escopo completo) |
| `simulador-operadora/API.md` | Documentação da API da SaúdeMais |

Os códigos TUSS, carteirinhas e CRMs são fictícios.

## Parte 1 · Entendimento do problema

| Item | |
|---|---|
| **O processo de hoje**, da mensagem do paciente até o exame marcado, com os sistemas envolvidos e onde cada pessoa entra. Pode ser lista ou diagrama | Obrigatório |
| **Perguntas para o Marcelo** antes de propor qualquer coisa: de 5 a 10, da mais importante para a menos importante, com uma linha explicando por que cada uma importa | Obrigatório |
| **Onde está a dor de verdade.** Onde o tempo e o dinheiro se perdem? O que é problema de processo e o que é problema de tecnologia? | Opcional |
| **O que arrumar antes de automatizar**, se achar que tem algo | Opcional |
| **Como medir se a solução funcionou**: quais números medir antes e depois | Opcional |

## Parte 2 · Solução proposta

| Item | |
|---|---|
| **Desenho da arquitetura**: componentes, sistemas externos (WhatsApp, SaúdeMais, VivaCoop, LabSys, AgendaFácil) e como os dados passam entre eles. Qualquer ferramenta serve (Mermaid, draw.io, Excalidraw, foto de papel) | Obrigatório |
| **Onde entra IA, onde entra regra fixa e onde entra uma pessoa**, com o porquê de cada escolha | Obrigatório |
| **O que fica fora** da primeira versão | Obrigatório |
| **Para cada componente**, o que faz e com que tecnologia você faria | Opcional |
| **Ciclo de vida de uma solicitação**: os estados possíveis e o que faz ela passar de um para outro, inclusive quando a operadora demora dias | Opcional |
| **Estratégia por sistema externo**, sabendo que uma operadora tem API instável, outra só tem portal com captcha e a agenda não tem API | Opcional |
| **Dados de saúde (LGPD)**: o que você responderia para a encarregada de dados | Opcional |
| **Os três maiores riscos** do projeto e o que fazer com cada um | Opcional |

Se achar que parte do que o cliente pediu não deveria ser feita do jeito que ele pediu, diga isso e explique.

## Parte 3 · Estimativa

| Item | |
|---|---|
| **Fases e entregas.** A gente trabalha com entregas a cada duas semanas e escopo fechado por fase. Diga o que o cliente recebe ao fim de cada fase | Obrigatório |
| **Tarefas com esforço**, com um valor mínimo e um máximo para cada uma | Obrigatório |
| **Equipe**: perfis (não nomes) e a dedicação de cada um | Obrigatório |
| **Custos que continuam depois da entrega**: servidor, modelo de IA, WhatsApp, outros serviços, com a conta e as premissas | Opcional |
| **A maior incerteza** da estimativa e o que faria para reduzi-la | Opcional |

Toda suposição precisa estar marcada como suposição. Uma estimativa com premissas claras vale mais que um número "preciso" sem explicação.

## Parte 4 · Implementação

No nosso método, a primeira coisa construída é a parte mais arriscada, com dado real. Aqui é o **coração do processo: decidir o que fazer com cada solicitação**. A leitura da foto do pedido, o WhatsApp e a agenda ficam fora: as solicitações já chegam transcritas em JSON.

### Regras

| Regra | Descrição | Escopo |
|---|---|---|
| R1 | **Identificar o exame.** Cada exame escrito precisa corresponder a exatamente um exame do catálogo, pelos sinônimos, sem diferenciar maiúscula, acento ou espaço extra. Nenhum candidato: `NAO_IDENTIFICADO`. Mais de um: `AMBIGUO` | Mínimo |
| R2 | **Particular** não pede autorização e não segue regras de operadora. A solicitação mostra o valor total pela tabela | Mínimo |
| R3 | **Periodicidade.** Se a regra da operadora tem periodicidade mínima e o histórico mostra o mesmo exame dentro do prazo, o exame fica `BLOQUEADO_PERIODICIDADE` e não é pedido à operadora. Vale mesmo para exame que não exige autorização (é o que gera glosa) | Mínimo |
| R4 | **Idade mínima.** Se a regra tem idade mínima e o paciente é mais novo, o exame fica `BLOQUEADO_IDADE` e não é pedido à operadora | Mínimo |
| R9 | **Unidades e preparo.** Para os exames liberados, listar as unidades **da cidade do paciente** que fazem todos eles, e o jejum necessário (o maior entre os exames) | Mínimo |
| R10 | **Estado final.** `PRONTA_PARA_AGENDAR` só quando todos os exames estão liberados ou autorizados. Qualquer outro caso: `REVISAO_HUMANA`, dizendo o que a pessoa precisa fazer. No escopo mínimo, exame que exige autorização fica `AGUARDANDO_AUTORIZACAO` | Mínimo |
| R5 | **Beneficiário SaúdeMais.** Antes de pedir qualquer autorização, consultar o beneficiário. Inexistente ou suspenso: a solicitação vai para uma pessoa e nenhuma autorização é pedida | Completo |
| R6 | **Autorização SaúdeMais.** Exame que exige autorização é pedido pela API e acompanhado até a decisão final (`AUTORIZADA`, `NEGADA` ou `PENDENTE_DOCUMENTACAO`). O serviço precisa lidar com `503`, `429` e demora sem desistir à toa e sem travar as outras solicitações | Completo |
| R7 | **Sem pedido em dobro.** O mesmo exame da mesma solicitação nunca pode virar dois pedidos na operadora, nem com retentativa, nem com o serviço reiniciando, nem com o paciente mandando a mesma solicitação de novo (mesmo `id_externo`). Solicitação repetida aponta para a original | Completo |
| R8 | **VivaCoop** não tem API. Exame que exige autorização vira tarefa para uma pessoa pedir no portal | Completo |
| R11 | **Histórico.** Cada mudança de estado fica registrada com data e hora | Completo |

### Escopo mínimo (obrigatório)

Um programa (pode ser de linha de comando) que lê as 11 solicitações de `material/solicitacoes/`, aplica as regras do escopo mínimo e grava o resultado de cada uma em `saida/`: o estado final, a situação de cada exame e, quando houver, as unidades, o jejum, o valor e o que a pessoa precisa fazer.

- **Linguagem:** Python ou TypeScript/Node. Se quiser usar outra, explique o motivo no README.
- **Testes automatizados** das regras do escopo mínimo.
- **README** com: como instalar, como rodar, como rodar os testes, as decisões que você tomou e o que ficou de fora.

### Escopo completo (opcional)

Se quiser ir além, transforme o programa num serviço que conversa com a operadora. Pode fazer só uma parte (por exemplo, só R5 e R6) e dizer no README até onde foi.

| Rota | O que faz |
|---|---|
| `POST /solicitacoes` | Recebe uma solicitação no formato de `material/solicitacoes/*.json`. Responde rápido, com o identificador e o estado atual. O processamento pode continuar depois da resposta |
| `GET /solicitacoes/{id}` | Estado atual, situação de cada exame e histórico de eventos |
| `GET /fila-humana` | Solicitações que precisam de uma pessoa, com o que ela precisa fazer em cada uma |

- Suba o simulador com `python3 simulador-operadora/servidor.py` e leia `simulador-operadora/API.md`. **Não altere o simulador**: o avaliador roda a versão original.
- Guarde o estado de forma que sobreviva a reiniciar o serviço.
- Os testes não podem depender de esperar a operadora de verdade: simule ou controle o tempo.

### Extras (opcionais)

- Uma tela simples para a pessoa do atendimento ver a fila e resolver uma pendência.
- A mensagem que seria mandada ao paciente no WhatsApp em cada estado final.
- Rodar tudo com Docker Compose.
- Uma regra nova que você acha que falta, com justificativa.

Uso de modelo de IA (LLM) dentro do código é opcional. Se usar, o projeto precisa rodar e passar nos testes sem chave de API. Explique o que o LLM faz e o que acontece quando ele erra.

## Uso de IA para fazer o teste

Pode usar assistente de IA (Claude, ChatGPT, Copilot etc.). A gente usa no dia a dia. Só pedimos duas coisas:

1. No README, uma seção "Como usei IA": para quê usou e o que você mudou no que ela gerou.
2. Você precisa entender tudo o que entregou. Na conversa de devolutiva vamos pedir para você explicar trechos do código e fazer uma alteração ao vivo.

## Como entregar

Um repositório **privado** no GitHub, com acesso para os e-mails indicados na mensagem que você recebeu com este teste:

```
README.md        como rodar, decisões, o que ficou de fora, "Como usei IA"
PROPOSTA.md      documento da proposta (ou PROPOSTA.pdf), com o desenho da arquitetura
src/             o código (ou a estrutura que preferir)
tests/
saida/           resultado das 11 solicitações
```

Mande o link por e-mail até o fim do quarto dia.

## Depois da entrega

Vamos marcar uma conversa com três momentos:

1. Você apresenta a proposta como se a gente fosse o Marcelo.
2. Perguntas sobre as suas escolhas.
3. Uma alteração no código, ao vivo.

## Dúvidas

Se algo não estiver claro, mande e-mail. Perguntar faz parte do trabalho. Se preferir não esperar a resposta, faça uma suposição, escreva qual foi e siga em frente.

Boa sorte!
