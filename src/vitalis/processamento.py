"""Composição dos resultados; o motor trabalha exclusivamente em memória."""

from decimal import Decimal

from vitalis.modelos import EstadoExame, Referencias, Solicitacao
from vitalis.regras import (
    avaliar_elegibilidade, construir_indice, identificar, normalizar, pendencia, unidades_e_preparo,
)


def resultado_base(arquivo_entrada: str, id_externo: str | None) -> dict:
    return {
        "arquivo_entrada": arquivo_entrada, "id_externo": id_externo,
        "estado_final": "REVISAO_HUMANA", "exames": [], "pendencias": [],
        "exames_liberados": [], "unidades_compativeis": [], "jejum_horas": None,
        "valor_total_particular": None, "subtotal_identificado_particular": None,
        "moeda": "BRL",
    }


def resultado_invalido(arquivo_entrada: str, id_externo: str | None, erro: str) -> dict:
    resultado = resultado_base(arquivo_entrada, id_externo)
    resultado["erro_entrada"] = erro
    resultado["pendencias"].append(pendencia(
        "DADOS_INVALIDOS", erro, "Corrigir os dados de entrada e executar novamente.",
    ))
    return resultado


def processar_solicitacao(
    solicitacao: Solicitacao, referencias: Referencias, arquivo_entrada: str,
    indice: dict[str, tuple[str, ...]] | None = None,
) -> dict:
    indice = construir_indice(referencias.exames) if indice is None else indice
    resultado = resultado_base(arquivo_entrada, solicitacao.id_externo)
    resultado["data_solicitacao"] = solicitacao.data_solicitacao.isoformat()
    resultado["paciente_id"] = solicitacao.paciente.id
    resultado["cidade"] = solicitacao.paciente.cidade
    resultado["operadora"] = solicitacao.operadora
    particular = normalizar(solicitacao.operadora) == "particular"
    identificados: dict[str, int] = {}
    liberados = {}
    subtotal = Decimal("0.00")
    for posicao, original in enumerate(solicitacao.exames_escritos, 1):
        candidatos = identificar(original, indice)
        item = {
            "indice": posicao, "texto_original": original, "codigo_interno": None,
            "nome": None, "codigo_tuss": None,
            "candidatos": [{"codigo_interno": c, "nome": referencias.exames[c].nome} for c in candidatos],
            "motivos": [], "duplicado_de": None, "preco_particular": None,
        }
        if not candidatos:
            item["estado"] = EstadoExame.NAO_IDENTIFICADO
            item["motivos"] = [pendencia(
                "NAO_IDENTIFICADO", "Nenhuma correspondência exata no catálogo.",
                "Conferir o pedido médico e esclarecer o nome do exame com o responsável.",
            )]
        elif len(candidatos) > 1:
            item["estado"] = EstadoExame.AMBIGUO
            item["motivos"] = [pendencia(
                "AMBIGUO", "O termo corresponde a mais de um exame do catálogo.",
                "Conferir o pedido e esclarecer qual dos candidatos foi solicitado.",
            )]
        else:
            codigo = candidatos[0]
            exame = referencias.exames[codigo]
            item.update(codigo_interno=codigo, nome=exame.nome, codigo_tuss=exame.codigo_tuss)
            item["estado"], item["motivos"] = avaliar_elegibilidade(exame, solicitacao, referencias)
            if codigo in identificados:
                item["duplicado_de"] = identificados[codigo]
                item["motivos"].append(pendencia(
                    "EXAME_REPETIDO", "O mesmo código aparece mais de uma vez na solicitação.",
                    "Conferir a repetição antes de agendar; o orçamento conta esse código uma única vez.",
                    primeiro_indice=identificados[codigo],
                ))
            else:
                identificados[codigo] = posicao
                if particular:
                    subtotal += exame.preco_particular
            if particular:
                item["preco_particular"] = format(exame.preco_particular, ".2f")
            if item["estado"] == EstadoExame.LIBERADO:
                liberados[codigo] = exame
        resultado["exames"].append(item)
        resultado["pendencias"].extend(dict(p, indice_exame=posicao) for p in item["motivos"])

    unidades, jejum = unidades_e_preparo(list(liberados.values()), solicitacao.paciente.cidade, referencias.unidades)
    resultado["exames_liberados"] = list(liberados)
    resultado["unidades_compativeis"] = [
        {"codigo": u.codigo, "nome": u.nome, "cidade": u.cidade} for u in unidades
    ]
    resultado["jejum_horas"] = jejum
    if liberados and not unidades:
        resultado["pendencias"].append(pendencia(
            "SEM_UNIDADE_COMPATIVEL", "Nenhuma unidade da cidade realiza todos os exames liberados.",
            "Revisar a viabilidade do atendimento com o paciente; não agendar automaticamente nem trocar a cidade.",
        ))
    if particular:
        resultado["subtotal_identificado_particular"] = format(subtotal, ".2f")
        if all(e["codigo_interno"] is not None for e in resultado["exames"]):
            resultado["valor_total_particular"] = format(subtotal, ".2f")
    if resultado["exames"] and not resultado["pendencias"] and all(
        e["estado"] == EstadoExame.LIBERADO for e in resultado["exames"]
    ):
        resultado["estado_final"] = "PRONTA_PARA_AGENDAR"
    return resultado
