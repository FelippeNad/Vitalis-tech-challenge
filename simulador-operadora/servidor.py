"""Simulador da API da operadora SaúdeMais (fictícia).

Só usa a biblioteca padrão do Python (3.10 ou mais novo).

    python3 servidor.py            # sobe em http://localhost:8081
    PORTA=9000 python3 servidor.py

Leia API.md antes de integrar. Não altere este arquivo: o avaliador roda a versão original.
"""

import json
import os
import threading
import time
import uuid
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORTA = int(os.environ.get("PORTA", "8081"))
SEGUNDOS_DE_ANALISE = float(os.environ.get("SEGUNDOS_DE_ANALISE", "3"))
LIMITE_POR_SEGUNDO = 5

BENEFICIARIOS = {
    "SM-1001": {"nome": "Ana Ribeiro", "plano": "PREMIUM", "situacao": "ATIVO"},
    "SM-1002": {"nome": "Bruno Kato", "plano": "ESSENCIAL", "situacao": "ATIVO"},
    "SM-1003": {"nome": "Carla Mendes", "plano": "PREMIUM", "situacao": "ATIVO"},
    "SM-1004": {"nome": "Davi Lopes", "plano": "PREMIUM", "situacao": "SUSPENSO"},
    "SM-1006": {"nome": "Elisa Prado", "plano": "PREMIUM", "situacao": "ATIVO"},
    "SM-1007": {"nome": "Isabela Rocha", "plano": "ESSENCIAL", "situacao": "ATIVO"},
}

# Procedimentos que exigem autorização na SaúdeMais (código TUSS fictício).
EXIGEM_AUTORIZACAO = {
    "99000008": "Vitamina D",
    "99000013": "Ultrassonografia de abdome total",
    "99000014": "Tomografia de crânio",
    "99000015": "Ressonância de joelho",
}
NAO_COBERTOS_NO_ESSENCIAL = {"99000015"}
EXIGEM_INDICACAO_CLINICA = {"99000014", "99000015"}

trava = threading.Lock()
autorizacoes = {}  # protocolo -> dados
por_chave = {}  # Idempotency-Key -> protocolo
chaves_vistas = set()
chamadas_recentes = deque()
estatisticas = {"requisicoes": 0, "autorizacoes_criadas": 0, "respostas_429": 0, "respostas_503": 0}


def decidir(pedido):
    beneficiario = BENEFICIARIOS[pedido["carteirinha"]]
    tuss = pedido["codigo_tuss"]
    if beneficiario["situacao"] != "ATIVO":
        return "NEGADA", "Beneficiário com contrato suspenso"
    if beneficiario["plano"] == "ESSENCIAL" and tuss in NAO_COBERTOS_NO_ESSENCIAL:
        return "NEGADA", "Procedimento não coberto pelo plano ESSENCIAL"
    if tuss in EXIGEM_INDICACAO_CLINICA and not (pedido.get("indicacao_clinica") or "").strip():
        return "PENDENTE_DOCUMENTACAO", "Enviar indicação clínica assinada pelo médico"
    return "AUTORIZADA", None


def visao(protocolo):
    a = autorizacoes[protocolo]
    corpo = {"protocolo": protocolo, "codigo_tuss": a["codigo_tuss"], "carteirinha": a["carteirinha"]}
    if time.monotonic() - a["criada_em"] < SEGUNDOS_DE_ANALISE:
        corpo["situacao"] = "EM_ANALISE"
        return corpo
    situacao, motivo = a["decisao"]
    corpo["situacao"] = situacao
    if situacao == "AUTORIZADA":
        corpo["senha"] = "SM" + protocolo[-6:].upper()
    else:
        corpo["motivo"] = motivo
    return corpo


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print("[operadora] " + fmt % args)

    def responder(self, status, corpo=None, cabecalhos=None):
        dados = json.dumps(corpo or {}, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        for k, v in (cabecalhos or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def acima_do_limite(self):
        agora = time.monotonic()
        with trava:
            estatisticas["requisicoes"] += 1
            while chamadas_recentes and agora - chamadas_recentes[0] > 1:
                chamadas_recentes.popleft()
            if len(chamadas_recentes) >= LIMITE_POR_SEGUNDO:
                estatisticas["respostas_429"] += 1
                return True
            chamadas_recentes.append(agora)
        return False

    def do_GET(self):
        if self.path == "/_admin/estatisticas":
            with trava:
                return self.responder(200, dict(estatisticas))
        if self.acima_do_limite():
            return self.responder(429, {"erro": "Limite de 5 requisições por segundo"}, {"Retry-After": "1"})
        partes = self.path.strip("/").split("/")
        if len(partes) == 2 and partes[0] == "beneficiarios":
            b = BENEFICIARIOS.get(partes[1])
            if not b:
                return self.responder(404, {"erro": "Beneficiário não encontrado"})
            return self.responder(200, {"carteirinha": partes[1], **b})
        if len(partes) == 2 and partes[0] == "autorizacoes":
            with trava:
                if partes[1] not in autorizacoes:
                    return self.responder(404, {"erro": "Protocolo não encontrado"})
                return self.responder(200, visao(partes[1]))
        return self.responder(404, {"erro": "Rota não encontrada"})

    def do_POST(self):
        if self.path == "/_admin/reiniciar":
            with trava:
                autorizacoes.clear()
                por_chave.clear()
                chaves_vistas.clear()
                for k in estatisticas:
                    estatisticas[k] = 0
            return self.responder(200, {"ok": True})
        if self.acima_do_limite():
            return self.responder(429, {"erro": "Limite de 5 requisições por segundo"}, {"Retry-After": "1"})
        if self.path != "/autorizacoes":
            return self.responder(404, {"erro": "Rota não encontrada"})
        chave = self.headers.get("Idempotency-Key")
        if not chave:
            return self.responder(400, {"erro": "Cabeçalho Idempotency-Key é obrigatório"})
        try:
            pedido = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except json.JSONDecodeError:
            return self.responder(400, {"erro": "JSON inválido"})
        with trava:
            if chave in por_chave:
                return self.responder(200, visao(por_chave[chave]))
            faltando = [c for c in ("carteirinha", "codigo_tuss", "data_solicitacao") if not pedido.get(c)]
            if faltando:
                return self.responder(422, {"erro": "Campos obrigatórios: " + ", ".join(faltando)})
            if pedido["carteirinha"] not in BENEFICIARIOS:
                return self.responder(422, {"erro": "Beneficiário não encontrado"})
            if pedido["codigo_tuss"] not in EXIGEM_AUTORIZACAO:
                return self.responder(422, {"erro": "Procedimento não exige autorização prévia"})
            if chave not in chaves_vistas:
                chaves_vistas.add(chave)
                if len(chaves_vistas) % 2 == 1:
                    # Instabilidade: a primeira tentativa de metade das chaves novas falha.
                    # Repetir com a mesma chave funciona.
                    estatisticas["respostas_503"] += 1
                    return self.responder(503, {"erro": "Serviço temporariamente indisponível"})
            protocolo = "AUT-" + uuid.uuid4().hex[:10]
            autorizacoes[protocolo] = {**pedido, "criada_em": time.monotonic(), "decisao": decidir(pedido)}
            por_chave[chave] = protocolo
            estatisticas["autorizacoes_criadas"] += 1
            return self.responder(202, visao(protocolo))


if __name__ == "__main__":
    print(f"Simulador SaúdeMais em http://localhost:{PORTA} (análise leva {SEGUNDOS_DE_ANALISE:g}s)")
    ThreadingHTTPServer(("", PORTA), Handler).serve_forever()
