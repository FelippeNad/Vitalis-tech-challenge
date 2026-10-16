# API de autorização da SaúdeMais (simulador)

> Operadora fictícia. Este simulador imita o comportamento da API real descrito pela operadora, inclusive as falhas.

Para subir: `python3 servidor.py` (Python 3.10 ou mais novo, sem dependências). Endereço padrão: `http://localhost:8081`.

## Como a operadora funciona

- A autorização é **assíncrona**: você pede, recebe um protocolo, e a decisão sai depois de alguns segundos (no simulador, 3 segundos; na operadora real, de minutos a dias).
- Só se pede autorização para procedimento que **exige** autorização. Pedir para outro procedimento devolve erro.
- A API é **instável**: às vezes responde `503`. Tentar de novo com a mesma `Idempotency-Key` é seguro.
- Limite de **5 requisições por segundo**. Acima disso, responde `429` com o cabeçalho `Retry-After` (em segundos).
- A operadora cobra a análise de cada pedido de autorização criado. Pedido duplicado custa dinheiro para o laboratório.

## GET /beneficiarios/{carteirinha}

Consulta o beneficiário.

`200`:

```json
{ "carteirinha": "SM-1001", "nome": "Ana Ribeiro", "plano": "PREMIUM", "situacao": "ATIVO" }
```

`situacao` pode ser `ATIVO` ou `SUSPENSO`. Carteirinha inexistente devolve `404`.

## POST /autorizacoes

Pede autorização de **um** procedimento.

Cabeçalho obrigatório: `Idempotency-Key: <texto único que você escolhe>`. Repetir a mesma chave devolve o mesmo protocolo e não cria um pedido novo.

```json
{
  "carteirinha": "SM-1003",
  "codigo_tuss": "99000013",
  "data_solicitacao": "2026-10-08",
  "indicacao_clinica": "Check-up"
}
```

| Resposta | Quando |
|---|---|
| `202` | Pedido criado. O corpo traz `protocolo` e `situacao: EM_ANALISE` |
| `200` | Chave já usada antes. Devolve o mesmo pedido |
| `400` | Sem `Idempotency-Key` ou JSON inválido |
| `422` | Campo faltando, beneficiário inexistente ou procedimento que não exige autorização |
| `429` | Acima do limite. Espere o `Retry-After` |
| `503` | Instabilidade. Tente de novo com a mesma chave |

## GET /autorizacoes/{protocolo}

Consulta a situação de um pedido.

```json
{ "protocolo": "AUT-3f9c1a2b7d", "codigo_tuss": "99000013", "carteirinha": "SM-1003", "situacao": "AUTORIZADA", "senha": "SM1A2B7D" }
```

| situacao | Significado | Campos extras |
|---|---|---|
| `EM_ANALISE` | Ainda não decidiu. Consulte de novo mais tarde | |
| `AUTORIZADA` | Pode fazer o exame | `senha` |
| `NEGADA` | Não autorizado | `motivo` |
| `PENDENTE_DOCUMENTACAO` | Falta documento | `motivo` |

## Rotas de apoio (só do simulador)

| Rota | Para quê |
|---|---|
| `GET /_admin/estatisticas` | Quantas requisições, autorizações criadas, respostas `429` e `503` |
| `POST /_admin/reiniciar` | Zera tudo. Use entre execuções de teste |

As rotas `/_admin` não contam no limite de requisições.
