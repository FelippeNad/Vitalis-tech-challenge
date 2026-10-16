from dataclasses import replace
from datetime import date, timedelta

import pytest

from vitalis.modelos import HistoricoExame, RegraOperadora
from vitalis.regras import avaliar_elegibilidade


@pytest.mark.parametrize("dias,esperado", [(0, "BLOQUEADO_PERIODICIDADE"), (89, "BLOQUEADO_PERIODICIDADE"), (90, "LIBERADO"), (91, "LIBERADO")])
@pytest.mark.parametrize("anterior", ["SAUDEMAIS", "VIVACOOP", "PARTICULAR"])
def test_periodicidade_fronteiras_sem_autorizacao(referencias, solicitar, dias, esperado, anterior):
    s = solicitar(["Hb glicada"])
    h = HistoricoExame("P001", "HBA1C", s.data_solicitacao - timedelta(days=dias), anterior)
    r = replace(referencias, historico=(h,))
    estado, motivos = avaliar_elegibilidade(r.exames["HBA1C"], s, r)
    assert estado == esperado
    if motivos:
        assert motivos[0]["detalhes"]["intervalo_dias"] == dias
        assert motivos[0]["detalhes"]["operadora_exame_anterior"] == anterior


@pytest.mark.parametrize("dias,esperado", [(364, "BLOQUEADO_PERIODICIDADE"), (365, "AGUARDANDO_AUTORIZACAO"), (366, "AGUARDANDO_AUTORIZACAO")])
def test_periodicidade_antes_de_autorizacao(referencias, solicitar, dias, esperado):
    s = solicitar(["Vitamina D"])
    r = replace(referencias, historico=(HistoricoExame("P001", "VITD", s.data_solicitacao - timedelta(days=dias), "PARTICULAR"),))
    estado, _ = avaliar_elegibilidade(r.exames["VITD"], s, r)
    assert estado == esperado


def test_historico_usa_paciente_exame_data_e_mais_recente(referencias, solicitar):
    s = solicitar(["Hb glicada"], data="2026-01-02")
    registros = (
        HistoricoExame("P001", "HBA1C", date(2025, 1, 1), "SAUDEMAIS"),
        HistoricoExame("P001", "HBA1C", date(2025, 12, 31), "VIVACOOP"),
        HistoricoExame("P001", "HBA1C", date(2026, 2, 1), "SAUDEMAIS"),
        HistoricoExame("OUTRO", "HBA1C", date(2026, 1, 1), "SAUDEMAIS"),
        HistoricoExame("P001", "HEMO", date(2026, 1, 1), "SAUDEMAIS"),
    )
    r = replace(referencias, historico=registros)
    estado, motivos = avaliar_elegibilidade(r.exames["HBA1C"], s, r)
    assert estado == "BLOQUEADO_PERIODICIDADE"
    assert motivos[0]["detalhes"]["intervalo_dias"] == 2
    r = replace(r, historico=registros[2:])
    assert avaliar_elegibilidade(r.exames["HBA1C"], s, r)[0] == "LIBERADO"


def test_periodicidade_e_do_convenio_atual(referencias, solicitar):
    s = solicitar(["Hb glicada"])
    regras = dict(referencias.regras)
    regras[("saudemais", "HBA1C")] = RegraOperadora("saudemais", "HBA1C", False, 30, None)
    r = replace(referencias, regras=regras, historico=(HistoricoExame("P001", "HBA1C", date(2026, 8, 20), "VIVACOOP"),))
    assert avaliar_elegibilidade(r.exames["HBA1C"], s, r)[0] == "LIBERADO"


@pytest.mark.parametrize("idade,operadora,esperado", [
    (39, "SAUDEMAIS", "BLOQUEADO_IDADE"), (40, "SAUDEMAIS", "LIBERADO"),
    (41, "SAUDEMAIS", "LIBERADO"), (39, "VIVACOOP", "BLOQUEADO_IDADE"),
    (40, "VIVACOOP", "AGUARDANDO_AUTORIZACAO"),
])
def test_idade_fronteira(referencias, solicitar, idade, operadora, esperado):
    s = solicitar(["PSA"], operadora=operadora, idade=idade)
    assert avaliar_elegibilidade(referencias.exames["PSA"], s, referencias)[0] == esperado


def test_particular_ignora_todas_regras_inclusive_registro_sintetico(referencias, solicitar):
    regras = dict(referencias.regras)
    regras[("particular", "VITD")] = RegraOperadora("particular", "VITD", True, 365, 99)
    r = replace(referencias, regras=regras)
    s = solicitar(["Vitamina D"], operadora=" Particular ", paciente_id="P009", idade=0)
    assert avaliar_elegibilidade(r.exames["VITD"], s, r) == ("LIBERADO", [])


def test_regra_ausente_significa_sem_limites(referencias, solicitar):
    s = solicitar(["PSA"], operadora="OUTRA", idade=1)
    assert avaliar_elegibilidade(referencias.exames["PSA"], s, referencias) == ("LIBERADO", [])


def test_dois_bloqueios_preservados_sem_autorizacao(referencias, solicitar):
    s = solicitar(["Vitamina D"], paciente_id="P009", idade=20)
    regras = dict(referencias.regras)
    regras[("saudemais", "VITD")] = RegraOperadora("saudemais", "VITD", True, 365, 40)
    r = replace(referencias, regras=regras)
    estado, motivos = avaliar_elegibilidade(r.exames["VITD"], s, r)
    assert estado == "BLOQUEADO_IDADE"
    assert [m["codigo"] for m in motivos] == ["BLOQUEADO_IDADE", "BLOQUEADO_PERIODICIDADE"]
