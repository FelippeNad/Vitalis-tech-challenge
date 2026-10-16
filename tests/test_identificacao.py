from dataclasses import replace

import pytest

from vitalis.regras import construir_indice, identificar, normalizar


@pytest.mark.parametrize("texto,codigo", [
    ("hMg", "HEMO"), ("  GLICEMIA   DE\tJEJUM ", "GLI"),
    ("PERFIL LIPÍDICO", "PERFIL-LIP"), ("tc de cra\u0302nio", "TC-CRANIO"),
    ("Hormônio tireoestimulante (TSH)", "TSH"), ("T4L", "T4L"),
])
def test_normalizacao_e_abreviacoes(referencias, texto, codigo):
    assert identificar(texto, construir_indice(referencias.exames)) == (codigo,)


def test_todos_nomes_e_sinonimos_preservam_candidato(referencias):
    indice = construir_indice(referencias.exames)
    for codigo, exame in referencias.exames.items():
        for termo in (exame.nome, *exame.sinonimos):
            assert codigo in identificar(termo, indice)


def test_ambiguidade_real_e_desconhecido(referencias):
    indice = construir_indice(referencias.exames)
    assert identificar(" COLESTEROL ", indice) == ("COL-T", "PERFIL-LIP")
    assert identificar("Eletrocardiograma", indice) == ()
    assert identificar("hemogama", indice) == ()  # Não corrige grafia.
    assert identificar("", indice) == ()


def test_nome_e_sinonimos_do_mesmo_codigo_nao_criam_ambiguidade(referencias):
    exame = replace(referencias.exames["HEMO"], sinonimos=("Hemograma completo", "HEMOGRAMA COMPLETO"))
    assert identificar(exame.nome, construir_indice({"HEMO": exame})) == ("HEMO",)


def test_normalizacao_nao_remove_pontuacao():
    assert normalizar("  ÁbC\n d  ") == "abc d"
    assert normalizar("T4-L") != normalizar("T4L")
