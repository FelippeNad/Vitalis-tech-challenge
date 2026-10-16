"""CLI local: python -m vitalis --material material --saida saida."""

import argparse
from collections import Counter
from pathlib import Path

from vitalis.adaptadores.arquivos import (
    carregar_referencias, gravar_resultado, ler_solicitacao, modelar_solicitacao,
)
from vitalis.processamento import processar_solicitacao, resultado_invalido
from vitalis.regras import construir_indice, pendencia


def processar_lote(material: Path, saida: Path, *, integrar_saudemais: bool = False) -> list[dict]:
    material, saida = material.resolve(), saida.resolve()
    if saida == material or saida.is_relative_to(material) or material.is_relative_to(saida):
        raise ValueError("a saída deve ficar separada dos insumos originais")
    referencias = carregar_referencias(material)
    entradas = sorted((material / "solicitacoes").glob("*.json"))
    if not entradas:
        raise ValueError("nenhuma solicitação JSON encontrada")
    indice = construir_indice(referencias.exames)
    if integrar_saudemais:
        # Importação tardia: o motor local não precisa de HTTPX.
        from vitalis.adaptadores import saudemais
        from vitalis.orquestracao.autorizacoes import integrar_resultado_saudemais
    resultados = []
    origens_por_id = {}
    for entrada in entradas:
        dados = None
        try:
            dados = ler_solicitacao(entrada)
            solicitacao = modelar_solicitacao(dados)
        except (ValueError, OSError) as erro:
            identificador = dados.get("id_externo") if isinstance(dados, dict) else None
            resultado = resultado_invalido(entrada.name, identificador if isinstance(identificador, str) else None, str(erro))
        else:
            resultado = processar_solicitacao(solicitacao, referencias, entrada.name, indice)
            if integrar_saudemais:
                # R7 parcial: reenvios no mesmo lote não criam nova cobrança.
                original = origens_por_id.get(solicitacao.id_externo)
                if original is not None:
                    resultado["integracao_saudemais"] = {
                        "duplicado_de_arquivo": original,
                        "autorizacoes": [],
                    }
                    resultado["pendencias"].append(pendencia(
                        "ID_EXTERNO_DUPLICADO",
                        f"Mesmo id_externo de {original}; nenhuma nova autorização enviada.",
                        "Conferir o pedido original antes de prosseguir.",
                    ))
                    resultado["estado_final"] = "REVISAO_HUMANA"
                else:
                    origens_por_id[solicitacao.id_externo] = entrada.name
                    resultado = integrar_resultado_saudemais(
                        dados=dados,
                        resultado=resultado,
                        referencias=referencias,
                        arquivo_entrada=entrada.name,
                        consultar_beneficiario=saudemais.consultar_beneficiario,
                        solicitar_autorizacao=saudemais.solicitar_autorizacao,
                        consultar_autorizacao=saudemais.consultar_autorizacao,
                    )
        gravar_resultado(saida / entrada.name, resultado)
        resultados.append(resultado)
    return resultados


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Aplica as regras locais Vitalis a cada solicitação JSON.")
    parser.add_argument("--material", type=Path, default=Path("material"))
    parser.add_argument("--saida", type=Path, default=None)
    parser.add_argument(
        "--integrar-saudemais", action="store_true",
        help="Integra autorizações SaúdeMais pela API local; grava por padrão em saida_integracao/.",
    )
    args = parser.parse_args(argv)
    destino = args.saida if args.saida is not None else Path(
        "saida_integracao" if args.integrar_saudemais else "saida"
    )
    try:
        resultados = processar_lote(args.material, destino, integrar_saudemais=args.integrar_saudemais)
    except (ValueError, OSError) as erro:
        parser.exit(1, f"Erro: {erro}\n")
    contagem = Counter(r["estado_final"] for r in resultados)
    print(f"{len(resultados)} resultados gravados em {destino}.")
    for estado, quantidade in sorted(contagem.items()):
        print(f"{estado}: {quantidade}")
    falhas = any(
        "erro_entrada" in r
        or r.get("integracao_saudemais", {}).get("falha_tecnica", False)
        for r in resultados
    )
    return int(falhas)


if __name__ == "__main__":
    raise SystemExit(main())
