"""CLI local: python -m vitalis --material material --saida saida."""

import argparse
from collections import Counter
from pathlib import Path

from vitalis.adaptadores.arquivos import (
    carregar_referencias, gravar_resultado, ler_solicitacao, modelar_solicitacao,
)
from vitalis.processamento import processar_solicitacao, resultado_invalido
from vitalis.regras import construir_indice


def processar_lote(material: Path, saida: Path) -> list[dict]:
    material, saida = material.resolve(), saida.resolve()
    if saida == material or saida.is_relative_to(material) or material.is_relative_to(saida):
        raise ValueError("a saída deve ficar separada dos insumos originais")
    referencias = carregar_referencias(material)
    entradas = sorted((material / "solicitacoes").glob("*.json"))
    if not entradas:
        raise ValueError("nenhuma solicitação JSON encontrada")
    indice = construir_indice(referencias.exames)
    resultados = []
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
        gravar_resultado(saida / entrada.name, resultado)
        resultados.append(resultado)
    return resultados


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Aplica as regras locais Vitalis a cada solicitação JSON.")
    parser.add_argument("--material", type=Path, default=Path("material"))
    parser.add_argument("--saida", type=Path, default=Path("saida"))
    args = parser.parse_args(argv)
    try:
        resultados = processar_lote(args.material, args.saida)
    except (ValueError, OSError) as erro:
        parser.exit(1, f"Erro: {erro}\n")
    contagem = Counter(r["estado_final"] for r in resultados)
    print(f"{len(resultados)} resultados gravados em {args.saida}.")
    for estado, quantidade in sorted(contagem.items()):
        print(f"{estado}: {quantidade}")
    return int(any("erro_entrada" in r for r in resultados))


if __name__ == "__main__":
    raise SystemExit(main())
