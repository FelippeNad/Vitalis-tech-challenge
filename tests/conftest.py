from pathlib import Path

import pytest

from vitalis.adaptadores.arquivos import carregar_referencias, ler_solicitacao, modelar_solicitacao

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def referencias():
    return carregar_referencias(RAIZ / "material")


@pytest.fixture
def dados():
    return ler_solicitacao(RAIZ / "material/solicitacoes/S01.json")


@pytest.fixture
def solicitar(dados):
    def criar(exames, operadora="SAUDEMAIS", idade=45, paciente_id="P001", cidade="Curitiba", data="2026-10-08"):
        dados["pedido_medico"]["exames_escritos"] = list(exames)
        dados["convenio"]["operadora"] = operadora
        dados["paciente"].update(id=paciente_id, idade=idade, cidade=cidade)
        dados["data_solicitacao"] = data
        return modelar_solicitacao(dados)
    return criar
