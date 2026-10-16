"""Leitura validada dos insumos e serialização JSON em UTF-8."""

import csv
import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from vitalis.modelos import (
    Exame, HistoricoExame, Paciente, Referencias, RegraOperadora, Solicitacao, Unidade,
)
from vitalis.regras import normalizar


def texto(valor: object, campo: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{campo}: texto não vazio obrigatório")
    return valor.strip()


def inteiro(valor: object, campo: str) -> int:
    if isinstance(valor, bool) or not isinstance(valor, (int, str)):
        raise ValueError(f"{campo}: inteiro não negativo obrigatório")
    try:
        numero = int(valor)
    except ValueError as erro:
        raise ValueError(f"{campo}: inteiro não negativo obrigatório") from erro
    if numero < 0:
        raise ValueError(f"{campo}: não pode ser negativo")
    return numero


def data_iso(valor: object, campo: str) -> date:
    valor = texto(valor, campo)
    try:
        resultado = date.fromisoformat(valor)
    except ValueError as erro:
        raise ValueError(f"{campo}: data inválida; use AAAA-MM-DD") from erro
    if resultado.isoformat() != valor:
        raise ValueError(f"{campo}: use AAAA-MM-DD")
    return resultado


def sim_nao(valor: str) -> bool:
    if valor not in {"sim", "nao"}:
        raise ValueError(f"valor sim/nao inválido: {valor!r}")
    return valor == "sim"


def ler_csv(caminho: Path, campos: str) -> list[dict[str, str]]:
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        if leitor.fieldnames != campos.split(","):
            raise ValueError(f"{caminho.name}: cabeçalho inesperado")
        linhas = list(leitor)
    for numero, linha in enumerate(linhas, 2):
        if None in linha or any(v is None for v in linha.values()):
            raise ValueError(f"{caminho.name}, linha {numero}: colunas inconsistentes")
    return linhas


def carregar_referencias(material: Path) -> Referencias:
    exames = {}
    for r in ler_csv(material / "exames.csv", "codigo_interno,nome,codigo_tuss,sinonimos,tipo,jejum_horas,preco_particular"):
        codigo = texto(r["codigo_interno"], "codigo_interno")
        if codigo in exames:
            raise ValueError(f"código de exame duplicado: {codigo}")
        try:
            preco = Decimal(r["preco_particular"])
        except InvalidOperation as erro:
            raise ValueError(f"preço inválido: {codigo}") from erro
        if not preco.is_finite() or preco < 0 or preco != preco.quantize(Decimal("0.01")):
            raise ValueError(f"preço inválido: {codigo}")
        if r["tipo"] not in {"laboratorio", "imagem"}:
            raise ValueError(f"tipo de exame inválido: {codigo}")
        exames[codigo] = Exame(
            codigo, texto(r["nome"], "nome"), texto(r["codigo_tuss"], "codigo_tuss"),
            tuple(s.strip() for s in r["sinonimos"].split("|") if s.strip()),
            r["tipo"], inteiro(r["jejum_horas"], "jejum_horas"), preco,
        )
    if not exames:
        raise ValueError("catálogo de exames vazio")

    def codigo_conhecido(codigo: str) -> str:
        if codigo not in exames:
            raise ValueError(f"referência a exame inexistente: {codigo}")
        return codigo

    regras = {}
    for r in ler_csv(material / "regras_operadoras.csv", "operadora,codigo_interno,exige_autorizacao,periodicidade_minima_dias,idade_minima"):
        operadora = normalizar(texto(r["operadora"], "operadora"))
        codigo = codigo_conhecido(r["codigo_interno"])
        chave = (operadora, codigo)
        if chave in regras:
            raise ValueError(f"regra duplicada: {chave}")
        regras[chave] = RegraOperadora(
            operadora, codigo, sim_nao(r["exige_autorizacao"]),
            inteiro(r["periodicidade_minima_dias"], "periodicidade") if r["periodicidade_minima_dias"] else None,
            inteiro(r["idade_minima"], "idade_minima") if r["idade_minima"] else None,
        )
    historico = tuple(
        HistoricoExame(texto(r["paciente_id"], "paciente_id"), codigo_conhecido(r["codigo_interno"]),
                       data_iso(r["data_realizacao"], "data_realizacao"), texto(r["operadora"], "operadora"))
        for r in ler_csv(material / "historico_exames.csv", "paciente_id,codigo_interno,data_realizacao,operadora")
    )
    unidades = []
    codigos_unidades = set()
    for r in ler_csv(material / "unidades.csv", "codigo,nome,cidade,faz_laboratorio,faz_imagem"):
        codigo = texto(r["codigo"], "codigo")
        if codigo in codigos_unidades:
            raise ValueError(f"unidade duplicada: {codigo}")
        codigos_unidades.add(codigo)
        imagens = frozenset(codigo_conhecido(c.strip()) for c in r["faz_imagem"].split("|") if c.strip())
        if any(exames[c].tipo != "imagem" for c in imagens):
            raise ValueError(f"faz_imagem contém exame de laboratório: {codigo}")
        unidades.append(Unidade(codigo, texto(r["nome"], "nome"), texto(r["cidade"], "cidade"),
                                sim_nao(r["faz_laboratorio"]), imagens))
    return Referencias(exames, regras, historico, tuple(unidades))


def modelar_solicitacao(dados: object) -> Solicitacao:
    if not isinstance(dados, dict):
        raise ValueError("solicitação deve ser objeto JSON")
    for campo in ("paciente", "convenio", "pedido_medico"):
        if not isinstance(dados.get(campo), dict):
            raise ValueError(f"{campo}: objeto obrigatório")
    paciente = dados["paciente"]
    exames = dados["pedido_medico"].get("exames_escritos")
    if not isinstance(exames, list) or not exames:
        raise ValueError("exames_escritos: lista não vazia obrigatória")
    for exame in exames:
        texto(exame, "exames_escritos")
    idade = paciente.get("idade")
    if type(idade) is not int:
        raise ValueError("paciente.idade: inteiro obrigatório")
    return Solicitacao(
        texto(dados.get("id_externo"), "id_externo"),
        data_iso(dados.get("data_solicitacao"), "data_solicitacao"),
        Paciente(texto(paciente.get("id"), "paciente.id"), inteiro(idade, "paciente.idade"),
                 texto(paciente.get("cidade"), "paciente.cidade")),
        texto(dados["convenio"].get("operadora"), "convenio.operadora"), tuple(exames),
    )


def ler_solicitacao(caminho: Path) -> object:
    return json.loads(caminho.read_text(encoding="utf-8-sig"))


def gravar_resultado(caminho: Path, resultado: dict) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(resultado, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
