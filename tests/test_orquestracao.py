
from pathlib import Path

from vitalis.adaptadores.arquivos import ler_solicitacao
from vitalis.orquestracao.autorizacoes import orquestrar_solicitacao
from vitalis.orquestracao.autorizacoes import iniciar_autorizacao_exame


RAIZ = Path(__file__).resolve().parents[1]


def test_consulta_quando_precisa_de_autorizacao(referencias):
    dados = ler_solicitacao(
        RAIZ / "material/solicitacoes/S03.json"
    )

    chamadas = []

    def consulta_fake(carteirinha):
        chamadas.append(carteirinha)
        return {"situacao": "ATIVO"}

    resultado = orquestrar_solicitacao(
        dados,
        referencias,
        consulta_fake,
    )

    assert chamadas == ["SM-1003"]
    assert resultado["integracao_saudemais"]["situacao_beneficiario"] == "ATIVO"
    assert resultado["estado_final"] == "REVISAO_HUMANA"


def test_nao_consulta_quando_tudo_esta_liberado(referencias):
    dados = ler_solicitacao(
        RAIZ / "material/solicitacoes/S01.json"
    )

    def consulta_fake(carteirinha):
        raise AssertionError("Não deveria consultar a operadora")

    resultado = orquestrar_solicitacao(
        dados,
        referencias,
        consulta_fake,
    )

    assert resultado["estado_final"] == "PRONTA_PARA_AGENDAR"

def test_inicia_autorizacao_somente_para_exame_pendente(referencias):
    dados = ler_solicitacao(
        RAIZ / "material/solicitacoes/S03.json"
    )

    chamadas = []

    def post_fake(**kwargs):
        chamadas.append(kwargs)
        return {
            "protocolo": "AUT-TESTE",
            "situacao": "EM_ANALISE",
        }

    resultado = iniciar_autorizacao_exame(
        dados,
        referencias,
        lambda _: {"situacao": "ATIVO"},
        post_fake,
        "USG-ABD",
        "vitalis-s03-usg-001",
    )

    assert len(chamadas) == 1
    assert chamadas[0]["codigo_tuss"] == "99000013"
    assert resultado["estado_final"] == "REVISAO_HUMANA"
    assert (
        resultado["integracao_saudemais"]["autorizacao_solicitada"]["protocolo"]
        == "AUT-TESTE"
    )


from vitalis.orquestracao.autorizacoes import acompanhar_autorizacao_exame


def test_autorizacao_nao_libera_solicitacao_com_outro_pendente(referencias):
    dados = ler_solicitacao(
        RAIZ / "material/solicitacoes/S03.json"
    )

    resultado = iniciar_autorizacao_exame(
        dados,
        referencias,
        lambda _: {"situacao": "ATIVO"},
        lambda **_: {
            "protocolo": "AUT-TESTE",
            "situacao": "EM_ANALISE",
        },
        "USG-ABD",
        "chave-teste-usg",
    )

    atualizado = acompanhar_autorizacao_exame(
        resultado,
        referencias,
        lambda _: {
            "protocolo": "AUT-TESTE",
            "codigo_tuss": "99000013",
            "carteirinha": "SM-1003",
            "situacao": "AUTORIZADA",
            "senha": "SM123",
        },
    )

    assert atualizado["exames"][0]["estado"] == "LIBERADO"
    assert atualizado["exames"][2]["estado"] == "AGUARDANDO_AUTORIZACAO"
    assert atualizado["estado_final"] == "REVISAO_HUMANA"
