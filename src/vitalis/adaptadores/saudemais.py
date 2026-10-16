
import time

import httpx

BASE_URL = "http://localhost:8081"

# Limite conservador abaixo das 5 requisições/segundo do simulador.
_ultimo_envio = 0.0


def _limitar_frequencia() -> None:
    global _ultimo_envio
    espera = 0.26 - (time.monotonic() - _ultimo_envio)
    if espera > 0:
        time.sleep(espera)
    _ultimo_envio = time.monotonic()


def _requisicao(metodo: str, caminho: str, **kwargs) -> dict:
    """Executa uma requisição com retentativas controladas."""

    with httpx.Client(base_url=BASE_URL, timeout=5.0) as cliente:
        for tentativa in range(3):
            _limitar_frequencia()
            resposta = cliente.request(metodo, caminho, **kwargs)

            if resposta.status_code in (429, 503) and tentativa < 2:
                if resposta.status_code == 429:
                    espera = float(resposta.headers.get("Retry-After", "1"))
                else:
                    espera = tentativa + 1

                time.sleep(espera)
                continue

            resposta.raise_for_status()
            return resposta.json()

    raise RuntimeError("Não foi possível concluir a requisição.")


def consultar_beneficiario(carteirinha: str) -> dict:
    return _requisicao("GET", f"/beneficiarios/{carteirinha}")


def solicitar_autorizacao(
    carteirinha: str,
    codigo_tuss: str,
    data_solicitacao: str,
    indicacao_clinica: str,
    chave_idempotencia: str,
) -> dict:
    return _requisicao(
        "POST",
        "/autorizacoes",
        headers={"Idempotency-Key": chave_idempotencia},
        json={
            "carteirinha": carteirinha,
            "codigo_tuss": codigo_tuss,
            "data_solicitacao": data_solicitacao,
            "indicacao_clinica": indicacao_clinica,
        },
    )


def consultar_autorizacao(protocolo: str) -> dict:
    return _requisicao("GET", f"/autorizacoes/{protocolo}")


if __name__ == "__main__":
    print(consultar_beneficiario("SM-1001"))
