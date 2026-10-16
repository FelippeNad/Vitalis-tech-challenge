"""Dados do domínio; nenhum acesso a arquivos ou serviços."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum


class EstadoExame(StrEnum):
    LIBERADO = "LIBERADO"
    NAO_IDENTIFICADO = "NAO_IDENTIFICADO"
    AMBIGUO = "AMBIGUO"
    BLOQUEADO_IDADE = "BLOQUEADO_IDADE"
    BLOQUEADO_PERIODICIDADE = "BLOQUEADO_PERIODICIDADE"
    AGUARDANDO_AUTORIZACAO = "AGUARDANDO_AUTORIZACAO"


@dataclass(frozen=True)
class Exame:
    codigo_interno: str
    nome: str
    codigo_tuss: str
    sinonimos: tuple[str, ...]
    tipo: str
    jejum_horas: int
    preco_particular: Decimal


@dataclass(frozen=True)
class RegraOperadora:
    operadora: str
    codigo_interno: str
    exige_autorizacao: bool
    periodicidade_minima_dias: int | None
    idade_minima: int | None


@dataclass(frozen=True)
class HistoricoExame:
    paciente_id: str
    codigo_interno: str
    data_realizacao: date
    operadora: str


@dataclass(frozen=True)
class Unidade:
    codigo: str
    nome: str
    cidade: str
    faz_laboratorio: bool
    faz_imagem: frozenset[str]


@dataclass(frozen=True)
class Paciente:
    id: str
    idade: int
    cidade: str


@dataclass(frozen=True)
class Solicitacao:
    id_externo: str
    data_solicitacao: date
    paciente: Paciente
    operadora: str
    exames_escritos: tuple[str, ...]


@dataclass(frozen=True)
class Referencias:
    exames: dict[str, Exame]
    regras: dict[tuple[str, str], RegraOperadora]
    historico: tuple[HistoricoExame, ...]
    unidades: tuple[Unidade, ...]
