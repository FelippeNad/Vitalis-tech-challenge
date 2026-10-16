import pytest

from vitalis.regras import unidades_e_preparo


@pytest.mark.parametrize("codigos,cidade,unidades,jejum", [
    (["HEMO", "GLI", "PERFIL-LIP"], "Curitiba", ["U01", "U02", "U03"], 12),
    (["USG-ABD", "GLI"], "Curitiba", ["U01", "U02"], 8),
    (["TC-CRANIO", "RM-JOELHO", "HEMO"], "Curitiba", ["U01"], 0),
    (["USG-ABD", "HEMO"], "  SAO JOSE DOS PINHAIS ", ["U04"], 8),
    (["TC-CRANIO"], "São José dos Pinhais", [], 0),
    (["HEMO"], "Outra cidade", [], 0),
    ([], "Curitiba", [], None),
])
def test_intersecao_cidade_jejum(referencias, codigos, cidade, unidades, jejum):
    compativeis, preparo = unidades_e_preparo([referencias.exames[c] for c in codigos], cidade, referencias.unidades)
    assert [u.codigo for u in compativeis] == unidades
    assert preparo == jejum
