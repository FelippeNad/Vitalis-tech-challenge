"""Regras puras: recebem dados em memória e não produzem efeitos externos."""

import unicodedata
from datetime import timedelta

from vitalis.modelos import EstadoExame, Exame, Referencias, Solicitacao, Unidade


def normalizar(texto: str) -> str:
    sem_acentos = "".join(
        c for c in unicodedata.normalize("NFD", texto.casefold())
        if unicodedata.category(c) != "Mn"
    )
    return " ".join(sem_acentos.split())


def construir_indice(exames: dict[str, Exame]) -> dict[str, tuple[str, ...]]:
    candidatos: dict[str, set[str]] = {}
    for exame in exames.values():
        for termo in (exame.nome, *exame.sinonimos):
            chave = normalizar(termo)
            if chave:
                candidatos.setdefault(chave, set()).add(exame.codigo_interno)
    return {termo: tuple(sorted(codigos)) for termo, codigos in candidatos.items()}


def identificar(texto: str, indice: dict[str, tuple[str, ...]]) -> tuple[str, ...]:
    return indice.get(normalizar(texto), ())


def pendencia(codigo: str, motivo: str, acao: str, **detalhes: object) -> dict:
    return {"codigo": codigo, "motivo": motivo, "acao": acao, "detalhes": detalhes}


def avaliar_elegibilidade(
    exame: Exame, solicitacao: Solicitacao, referencias: Referencias,
) -> tuple[EstadoExame, list[dict]]:
    if normalizar(solicitacao.operadora) == "particular":
        return EstadoExame.LIBERADO, []
    regra = referencias.regras.get((normalizar(solicitacao.operadora), exame.codigo_interno))
    if regra is None:
        return EstadoExame.LIBERADO, []

    motivos = []
    if regra.idade_minima is not None and solicitacao.paciente.idade < regra.idade_minima:
        motivos.append(pendencia(
            "BLOQUEADO_IDADE", "Idade inferior à mínima da operadora.",
            "Conferir a idade e orientar o paciente sobre o impedimento do convênio.",
            idade_informada=solicitacao.paciente.idade, idade_minima=regra.idade_minima,
        ))
    if regra.periodicidade_minima_dias is not None:
        anteriores = [
            h for h in referencias.historico
            if h.paciente_id == solicitacao.paciente.id
            and h.codigo_interno == exame.codigo_interno
            and h.data_realizacao <= solicitacao.data_solicitacao
        ]
        if anteriores:
            ultimo = max(anteriores, key=lambda h: h.data_realizacao)
            intervalo = (solicitacao.data_solicitacao - ultimo.data_realizacao).days
            if intervalo < regra.periodicidade_minima_dias:
                motivos.append(pendencia(
                    "BLOQUEADO_PERIODICIDADE", "Exame realizado dentro da periodicidade mínima.",
                    "Conferir o histórico e orientar sobre a primeira data permitida pela periodicidade; outras regras ainda se aplicam.",
                    data_ultimo_exame=ultimo.data_realizacao.isoformat(),
                    operadora_exame_anterior=ultimo.operadora, intervalo_dias=intervalo,
                    periodicidade_minima_dias=regra.periodicidade_minima_dias,
                    primeira_data_permitida=(ultimo.data_realizacao + timedelta(days=regra.periodicidade_minima_dias)).isoformat(),
                ))
    if motivos:
        # Idade tem precedência na representação; todos os bloqueios são preservados.
        return EstadoExame(motivos[0]["codigo"]), motivos
    if regra.exige_autorizacao:
        return EstadoExame.AGUARDANDO_AUTORIZACAO, [pendencia(
            "AGUARDANDO_AUTORIZACAO", "A operadora exige autorização prévia.",
            "Solicitar e confirmar a autorização com a operadora antes de agendar; o protótipo não realiza essa integração.",
            operadora=solicitacao.operadora,
        )]
    return EstadoExame.LIBERADO, []


def unidades_e_preparo(
    exames_liberados: list[Exame], cidade: str, unidades: tuple[Unidade, ...],
) -> tuple[list[Unidade], int | None]:
    if not exames_liberados:
        return [], None
    compativeis = [
        unidade for unidade in unidades
        if normalizar(unidade.cidade) == normalizar(cidade)
        and all(
            unidade.faz_laboratorio if e.tipo == "laboratorio"
            else e.codigo_interno in unidade.faz_imagem
            for e in exames_liberados
        )
    ]
    return sorted(compativeis, key=lambda u: u.codigo), max(e.jejum_horas for e in exames_liberados)
