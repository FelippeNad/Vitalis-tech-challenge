
"""Coordena o motor local e a consulta à operadora SaúdeMais."""

from collections.abc import Callable

from vitalis.adaptadores.arquivos import modelar_solicitacao
from vitalis.modelos import EstadoExame, Referencias
from vitalis.processamento import processar_solicitacao
from vitalis.regras import normalizar, pendencia


def orquestrar_solicitacao(
    dados: dict,
    referencias: Referencias,
    consultar_beneficiario: Callable[[str], dict],
) -> dict:

    # 1. Converte o JSON em uma solicitação válida.
    solicitacao = modelar_solicitacao(dados)

    # 2. Executa o motor determinístico existente.
    resultado = processar_solicitacao(
        solicitacao,
        referencias,
        "integracao.json",
    )

    # 3. Só a SaúdeMais será integrada nesta etapa.
    if normalizar(solicitacao.operadora) != "saudemais":
        return resultado

    # 4. Identifica exames que realmente precisam de autorização.
    pendentes = [
        item
        for item in resultado["exames"]
        if item["estado"] == EstadoExame.AGUARDANDO_AUTORIZACAO
        and item["duplicado_de"] is None
    ]

    if not pendentes:
        return resultado

    # 5. Obtém a carteirinha do JSON original.
    carteirinha = dados["convenio"].get("carteirinha")

    if not isinstance(carteirinha, str) or not carteirinha.strip():
        resultado["pendencias"].append(
            pendencia(
                "CARTEIRINHA_AUSENTE",
                "Carteirinha não informada.",
                "Solicitar carteirinha antes de consultar a operadora.",
            )
        )
        return resultado

    carteirinha = carteirinha.strip()

    # 6. Consulta a operadora pelo adaptador recebido.
    beneficiario = consultar_beneficiario(carteirinha)
    situacao = beneficiario.get("situacao")

    resultado["integracao_saudemais"] = {
        "carteirinha": carteirinha,
        "situacao_beneficiario": situacao,
    }

    # 7. Não permite avançar se o beneficiário não estiver ativo.
    if situacao != "ATIVO":
        resultado["pendencias"].append(
            pendencia(
                "BENEFICIARIO_NAO_ATIVO",
                "Beneficiário não está ativo ou situação não confirmada.",
                "Conferir situação antes de solicitar autorização.",
            )
        )

    return resultado

def iniciar_autorizacao_exame(
    dados: dict,
    referencias: Referencias,
    consultar_beneficiario: Callable[[str], dict],
    solicitar_autorizacao: Callable[..., dict],
    codigo_interno: str,
    chave_idempotencia: str,
) -> dict:
    """Solicita autorização somente para um exame elegível."""

    if not isinstance(chave_idempotencia, str) or not chave_idempotencia.strip():
        raise ValueError("É necessária uma chave de idempotência estável")

    # Executa o motor e verifica o beneficiário.
    resultado = orquestrar_solicitacao(
        dados, referencias, consultar_beneficiario
    )

    integracao = resultado.get("integracao_saudemais")

    if not integracao or integracao["situacao_beneficiario"] != "ATIVO":
        raise ValueError("Beneficiário SaúdeMais não confirmado como ativo")

    # Localiza o exame que necessita de autorização.
    exame_pendente = next((
        item for item in resultado["exames"]
        if item["codigo_interno"] == codigo_interno
        and item["estado"] == EstadoExame.AGUARDANDO_AUTORIZACAO
        and item["duplicado_de"] is None
    ), None)

    if exame_pendente is None:
        raise ValueError(
            f"Exame {codigo_interno} não está elegível para autorização"
        )

    indicacao = dados["pedido_medico"].get("indicacao_clinica")

    if not isinstance(indicacao, str) or not indicacao.strip():
        raise ValueError("Indicação clínica ausente")

    # Envia o POST utilizando o adaptador SaúdeMais.
    resposta = solicitar_autorizacao(
        carteirinha=integracao["carteirinha"],
        codigo_tuss=exame_pendente["codigo_tuss"],
        data_solicitacao=resultado["data_solicitacao"],
        indicacao_clinica=indicacao.strip(),
        chave_idempotencia=chave_idempotencia,
    )

    # Guarda o retorno no resultado deste processamento.
    integracao["autorizacao_solicitada"] = {
        "codigo_interno": codigo_interno,
        "protocolo": resposta["protocolo"],
        "situacao": resposta["situacao"],
    }

    return resultado


def acompanhar_autorizacao_exame(
    resultado: dict,
    referencias: Referencias,
    consultar_autorizacao: Callable[[str], dict],
) -> dict:
    """Consulta a operadora e atualiza o resultado da solicitação."""
    from copy import deepcopy
    from vitalis.regras import unidades_e_preparo

    atualizado = deepcopy(resultado)
    integracao = atualizado.get("integracao_saudemais", {})
    registro = integracao.get("autorizacao_solicitada")

    if not registro:
        raise ValueError("Não existe autorização iniciada neste resultado")

    # GET: consulta o protocolo criado anteriormente.
    resposta = consultar_autorizacao(registro["protocolo"])

    if resposta.get("protocolo") != registro["protocolo"]:
        raise ValueError("A operadora retornou outro protocolo")

    situacao = resposta.get("situacao")
    estados_validos = {
        "EM_ANALISE", "AUTORIZADA",
        "NEGADA", "PENDENTE_DOCUMENTACAO",
    }
    if situacao not in estados_validos:
        raise ValueError(f"Situação desconhecida: {situacao!r}")

    exame = next(
        (e for e in atualizado["exames"]
         if e["codigo_interno"] == registro["codigo_interno"]),
        None,
    )
    if exame is None:
        raise ValueError("Exame da autorização não encontrado")

    if resposta.get("codigo_tuss") not in (None, exame["codigo_tuss"]):
        raise ValueError("Código TUSS da autorização não confere")

    if resposta.get("carteirinha") not in (None, integracao["carteirinha"]):
        raise ValueError("Carteirinha da autorização não confere")

    registro["situacao"] = situacao
    if resposta.get("motivo"):
        registro["motivo_operadora"] = resposta["motivo"]

    # Nenhum desses estados libera o exame.
    if situacao != "AUTORIZADA":
        if situacao == "NEGADA":
            registro["acao_humana"] = "Analisar a negativa com a operadora."
        elif situacao == "PENDENTE_DOCUMENTACAO":
            registro["acao_humana"] = "Providenciar documentação manualmente."
        return atualizado

    senha = resposta.get("senha")
    if not isinstance(senha, str) or not senha:
        raise ValueError("Autorização sem senha de confirmação")

    registro["senha"] = senha

    # Somente um exame previamente elegível pode ser liberado.
    if exame["estado"] not in {
        EstadoExame.AGUARDANDO_AUTORIZACAO,
        EstadoExame.LIBERADO,
    }:
        raise ValueError("Exame bloqueado não pode ser liberado")

    exame["estado"] = EstadoExame.LIBERADO
    exame["motivos"] = [
        m for m in exame["motivos"]
        if m["codigo"] != "AGUARDANDO_AUTORIZACAO"
    ]

    atualizado["pendencias"] = [
        p for p in atualizado["pendencias"]
        if not (
            p.get("indice_exame") == exame["indice"]
            and p["codigo"] == "AGUARDANDO_AUTORIZACAO"
        )
    ]

    # Recalcula as unidades considerando o exame autorizado.
    codigos = list(dict.fromkeys(
        e["codigo_interno"] for e in atualizado["exames"]
        if e["estado"] == EstadoExame.LIBERADO
        and e["codigo_interno"] is not None
    ))

    atualizado["exames_liberados"] = codigos

    unidades, jejum = unidades_e_preparo(
        [referencias.exames[c] for c in codigos],
        atualizado["cidade"],
        referencias.unidades,
    )

    atualizado["unidades_compativeis"] = [
        {"codigo": u.codigo, "nome": u.nome, "cidade": u.cidade}
        for u in unidades
    ]
    atualizado["jejum_horas"] = jejum

    atualizado["pendencias"] = [
        p for p in atualizado["pendencias"]
        if p["codigo"] != "SEM_UNIDADE_COMPATIVEL"
    ]

    if codigos and not unidades:
        atualizado["pendencias"].append(pendencia(
            "SEM_UNIDADE_COMPATIVEL",
            "Nenhuma unidade compatível com os exames liberados.",
            "Solicitar revisão humana das unidades.",
        ))

    # A solicitação só fica pronta quando tudo estiver liberado.
    atualizado["estado_final"] = (
        "PRONTA_PARA_AGENDAR"
        if atualizado["exames"]
        and unidades
        and not atualizado["pendencias"]
        and all(
            e["estado"] == EstadoExame.LIBERADO
            for e in atualizado["exames"]
        )
        else "REVISAO_HUMANA"
    )

    return atualizado




def chave_idempotencia_exame(
    arquivo_entrada: str, dados: dict, item: dict,
) -> str:
    """Deriva chave estável por arquivo, exame e corpo do pedido.

    S03 e S11 são entradas independentes mesmo com id_externo repetido.
    A chave evita duplicidade enquanto a operadora mantém seu registro.
    """
    import hashlib
    import json

    pedido_medico = dados["pedido_medico"]
    identidade = {
        "arquivo": arquivo_entrada,
        "id_externo": dados["id_externo"],
        "paciente": dados["paciente"]["id"],
        "carteirinha": dados["convenio"].get("carteirinha"),
        "indice_exame": item["indice"],
        "codigo_interno": item["codigo_interno"],
        "codigo_tuss": item["codigo_tuss"],
        "data_solicitacao": dados["data_solicitacao"],
        "indicacao_clinica": pedido_medico.get("indicacao_clinica") or "",
    }
    dados_chave = json.dumps(
        identidade, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return "vitalis-" + hashlib.sha256(dados_chave.encode("utf-8")).hexdigest()[:32]


def integrar_resultado_saudemais(
    *,
    dados: dict,
    resultado: dict,
    referencias: Referencias,
    arquivo_entrada: str,
    consultar_beneficiario: Callable[[str], dict],
    solicitar_autorizacao: Callable[..., dict],
    consultar_autorizacao: Callable[[str], dict],
    tentativas_consulta: int = 4,
    intervalo_consulta: float = 1.1,
    aguardar: Callable[[float], None] | None = None,
) -> dict:
    """Integra os exames pendentes de uma solicitação sem alterar o motor local.

    Erros externos nunca liberam exames. Cada protocolo e estado é incluído
    no JSON; EM_ANALISE permanece pendente para uma próxima execução.
    """
    import time

    if aguardar is None:
        aguardar = time.sleep
    if tentativas_consulta < 1 or intervalo_consulta < 0:
        raise ValueError("Configuração de consulta inválida")
    if normalizar(resultado["operadora"]) != "saudemais":
        return resultado

    pendentes = [
        item for item in resultado["exames"]
        if item["estado"] == EstadoExame.AGUARDANDO_AUTORIZACAO
        and item["duplicado_de"] is None
    ]
    if not pendentes:
        return resultado

    cart = dados["convenio"].get("carteirinha")
    integracao = resultado.setdefault("integracao_saudemais", {})
    integracao["autorizacoes"] = []

    def registrar_pendencia(codigo: str, mensagem: str, acao: str, indice: int | None = None) -> None:
        info = pendencia(codigo, mensagem, acao)
        if indice is not None:
            info["indice_exame"] = indice
        resultado["pendencias"].append(info)
        resultado["estado_final"] = "REVISAO_HUMANA"

    if not isinstance(cart, str) or not cart.strip():
        registrar_pendencia(
            "CARTEIRINHA_AUSENTE", "Carteirinha SaúdeMais não informada.",
            "Solicitar a carteirinha antes de consultar a operadora.",
        )
        return resultado
    cart = cart.strip()
    integracao["carteirinha"] = cart

    try:
        beneficiario = consultar_beneficiario(cart)
        situacao = beneficiario.get("situacao")
    except Exception as erro:
        integracao["falha_tecnica"] = True
        registrar_pendencia(
            "FALHA_INTEGRACAO_SAUDEMAIS", f"Consulta ao beneficiário falhou: {erro}",
            "Reexecutar quando a API estiver disponível; não agendar automaticamente.",
        )
        return resultado

    integracao["situacao_beneficiario"] = situacao
    if situacao != "ATIVO":
        registrar_pendencia(
            "BENEFICIARIO_NAO_ATIVO", "Beneficiário não está ativo ou situação não confirmada.",
            "Conferir a situação com a operadora antes de solicitar autorizações.",
        )
        return resultado

    indicacao = dados["pedido_medico"].get("indicacao_clinica") or ""
    if not isinstance(indicacao, str):
        indicacao = ""
    # A API aceita indicação vazia, retornando PENDENTE_DOCUMENTACAO
    # para procedimentos que exigem documento assinado.

    for item in pendentes:
        chave = chave_idempotencia_exame(arquivo_entrada, dados, item)
        registro = {
            "indice_exame": item["indice"],
            "codigo_interno": item["codigo_interno"],
            "codigo_tuss": item["codigo_tuss"],
            "chave_idempotencia": chave,
        }
        try:
            pedido = solicitar_autorizacao(
                carteirinha=cart,
                codigo_tuss=item["codigo_tuss"],
                data_solicitacao=resultado["data_solicitacao"],
                indicacao_clinica=indicacao.strip(),
                chave_idempotencia=chave,
            )
            registro["protocolo"] = pedido["protocolo"]
            registro["situacao"] = pedido["situacao"]
            resultado["integracao_saudemais"]["autorizacao_solicitada"] = registro
            for tentativa in range(tentativas_consulta):
                if tentativa:
                    aguardar(intervalo_consulta)
                resultado = acompanhar_autorizacao_exame(
                    resultado, referencias, consultar_autorizacao,
                )
                registro = resultado["integracao_saudemais"]["autorizacao_solicitada"]
                if registro["situacao"] != "EM_ANALISE":
                    break
        except Exception as erro:
            # Uma falha após POST pode deixar uma autorização criada na operadora.
            # A chave é preservada para tentar novamente sem criar duplicata.
            registro["erro"] = str(erro)
            resultado["integracao_saudemais"]["falha_tecnica"] = True
            registrar_pendencia(
                "FALHA_INTEGRACAO_SAUDEMAIS",
                f"Falha na autorização do exame {item['codigo_interno']}: {erro}",
                "Repetir a operação com a mesma chave de idempotência.",
                item["indice"],
            )
        finally:
            # Acumula todas as tentativas no JSON, não somente a última.
            integracao = resultado["integracao_saudemais"]
            integracao.pop("autorizacao_solicitada", None)
            integracao["autorizacoes"].append(dict(registro))

    return resultado
