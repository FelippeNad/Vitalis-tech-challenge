import json
import shutil
import subprocess
import sys
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest

from vitalis.__main__ import processar_lote
from vitalis.adaptadores.arquivos import carregar_referencias, modelar_solicitacao
from vitalis.processamento import processar_solicitacao

RAIZ = Path(__file__).resolve().parents[1]


def test_leitura_modelagem_reais(referencias):
    assert (len(referencias.exames), len(referencias.regras), len(referencias.historico), len(referencias.unidades)) == (15, 11, 5, 4)
    assert referencias.exames["VITD"].preco_particular == Decimal("89.00")
    assert referencias.exames["HEMO"].codigo_tuss == "99000001"


@pytest.mark.parametrize("exames", [["Colesterol"], ["Eletrocardiograma"], ["PSA"], ["Hb glicada"], ["RM joelho"], ["HEMOGRAMA", "RM joelho"]])
def test_qualquer_impedimento_requer_revisao(referencias, solicitar, exames):
    r = processar_solicitacao(solicitar(exames, idade=35), referencias, "teste.json")
    assert r["estado_final"] == "REVISAO_HUMANA"
    assert r["pendencias"] and all(p["acao"] for p in r["pendencias"])


def test_unidades_e_preparo_so_para_liberados(referencias, solicitar):
    r = processar_solicitacao(solicitar(["HEMOGRAMA", "USG abdome total"]), referencias, "teste.json")
    assert r["exames_liberados"] == ["HEMO"]
    assert [u["codigo"] for u in r["unidades_compativeis"]] == ["U01", "U02", "U03"]
    assert r["jejum_horas"] == 0


def test_sem_liberados_nao_lista_unidades(referencias, solicitar):
    r = processar_solicitacao(solicitar(["RM joelho"]), referencias, "teste.json")
    assert r["unidades_compativeis"] == [] and r["jejum_horas"] is None


def test_sem_unidade_nao_libera_agendamento(referencias, solicitar):
    r = processar_solicitacao(solicitar(["TC cranio"], operadora="PARTICULAR", cidade="São José dos Pinhais"), referencias, "teste.json")
    assert r["exames"][0]["estado"] == "LIBERADO"
    assert r["estado_final"] == "REVISAO_HUMANA"
    assert r["pendencias"][0]["codigo"] == "SEM_UNIDADE_COMPATIVEL"


def test_orcamento_incompleto_nao_parece_total(referencias, solicitar):
    r = processar_solicitacao(solicitar(["Hemograma", "Colesterol", "Eletrocardiograma"], operadora="PARTICULAR"), referencias, "teste.json")
    assert r["valor_total_particular"] is None
    assert r["subtotal_identificado_particular"] == "25.00"
    assert r["exames"][1]["candidatos"] == [
        {"codigo_interno": "COL-T", "nome": "Colesterol total"},
        {"codigo_interno": "PERFIL-LIP", "nome": "Perfil lipídico"},
    ]


def test_item_repetido_preservado_sem_cobrar_duas_vezes(referencias, solicitar):
    s = solicitar(["  Hemograma ", "HMG"], operadora="PARTICULAR")
    r = processar_solicitacao(s, referencias, "teste.json")
    assert len(r["exames"]) == 2
    assert r["exames"][0]["texto_original"] == "  Hemograma "
    assert r["exames"][1]["duplicado_de"] == 1
    assert r["valor_total_particular"] == "25.00"
    assert r["estado_final"] == "REVISAO_HUMANA"


def test_valores_decimais_sem_erro_binario(referencias, solicitar):
    exames = dict(referencias.exames)
    exames["HEMO"] = replace(exames["HEMO"], preco_particular=Decimal("0.10"))
    exames["GLI"] = replace(exames["GLI"], preco_particular=Decimal("0.20"))
    r = processar_solicitacao(
        solicitar(["Hemograma", "Glicose"], operadora="PARTICULAR"),
        replace(referencias, exames=exames), "teste.json",
    )
    assert r["valor_total_particular"] == "0.30"
    assert r["estado_final"] == "PRONTA_PARA_AGENDAR"


@pytest.mark.parametrize("campo,valor", [
    ("data_solicitacao", "2026-02-30"), ("data_solicitacao", "20261008"),
    ("id_externo", ""), ("paciente", None), ("convenio", []),
])
def test_campos_invalidos(dados, campo, valor):
    dados[campo] = valor
    with pytest.raises(ValueError):
        modelar_solicitacao(dados)


@pytest.mark.parametrize("idade", [-1, True, 40.5, "40", None])
def test_idades_invalidas(dados, idade):
    dados["paciente"]["idade"] = idade
    with pytest.raises(ValueError):
        modelar_solicitacao(dados)


@pytest.mark.parametrize("exames", [[], None, "Hemograma", [None], [" "]])
def test_lista_exames_invalida(dados, exames):
    dados["pedido_medico"]["exames_escritos"] = exames
    with pytest.raises(ValueError):
        modelar_solicitacao(dados)


def test_onze_resultados_e_reexecucao_deterministica(tmp_path):
    saida = tmp_path / "saida"
    resultados = processar_lote(RAIZ / "material", saida)
    assert [r["estado_final"] for r in resultados] == [
        "PRONTA_PARA_AGENDAR", "REVISAO_HUMANA", "REVISAO_HUMANA", "REVISAO_HUMANA",
        "REVISAO_HUMANA", "REVISAO_HUMANA", "REVISAO_HUMANA", "REVISAO_HUMANA",
        "PRONTA_PARA_AGENDAR", "REVISAO_HUMANA", "REVISAO_HUMANA",
    ]
    esperados = [
        ["LIBERADO", "LIBERADO", "LIBERADO"],
        ["AGUARDANDO_AUTORIZACAO", "LIBERADO"],
        ["AGUARDANDO_AUTORIZACAO", "LIBERADO", "AGUARDANDO_AUTORIZACAO"],
        ["LIBERADO", "AGUARDANDO_AUTORIZACAO"],
        ["BLOQUEADO_PERIODICIDADE", "LIBERADO"],
        ["AGUARDANDO_AUTORIZACAO", "LIBERADO"],
        ["AGUARDANDO_AUTORIZACAO", "LIBERADO", "LIBERADO"],
        ["LIBERADO", "LIBERADO", "AMBIGUO"],
        ["LIBERADO", "LIBERADO", "LIBERADO"],
        ["BLOQUEADO_IDADE", "AGUARDANDO_AUTORIZACAO", "NAO_IDENTIFICADO"],
        ["AGUARDANDO_AUTORIZACAO", "LIBERADO", "AGUARDANDO_AUTORIZACAO"],
    ]
    for r, estados in zip(resultados, esperados, strict=True):
        assert [e["estado"] for e in r["exames"]] == estados
    arquivos = {p.name: p.read_bytes() for p in saida.glob("*.json")}
    assert len(arquivos) == 11
    for nome, conteudo in arquivos.items():
        assert json.loads(conteudo)["arquivo_entrada"] == nome
    s03, s11 = json.loads(arquivos["S03.json"]), json.loads(arquivos["S11.json"])
    assert s03["id_externo"] == s11["id_externo"] == "WPP-0003"
    assert resultados[8]["valor_total_particular"] == "162.00"
    assert resultados[8]["pendencias"] == []
    assert [u["codigo"] for u in s03["unidades_compativeis"]] == ["U04"]
    assert s03["jejum_horas"] == 12
    assert resultados[4]["exames"][0]["motivos"][0]["detalhes"]["intervalo_dias"] == 49
    processar_lote(RAIZ / "material", saida)
    assert arquivos == {p.name: p.read_bytes() for p in saida.glob("*.json")}


def test_lote_continua_apos_json_ou_dados_invalidos(tmp_path):
    material = tmp_path / "material"
    shutil.copytree(RAIZ / "material", material)
    (material / "solicitacoes/S01.json").write_text("{", encoding="utf-8")
    (material / "solicitacoes/S02.json").write_text("[]", encoding="utf-8")
    resultados = processar_lote(material, tmp_path / "saida")
    assert len(resultados) == 11
    assert all("erro_entrada" in r and r["estado_final"] == "REVISAO_HUMANA" for r in resultados[:2])
    assert "erro_entrada" not in resultados[2]


def test_referencias_invalidas_interrompem_sem_inventar_regras(tmp_path):
    material = tmp_path / "material"
    shutil.copytree(RAIZ / "material", material)
    caminho = material / "regras_operadoras.csv"
    caminho.write_text(caminho.read_text(encoding="utf-8").replace("sim", "talvez"), encoding="utf-8")
    with pytest.raises(ValueError, match="sim/nao"):
        carregar_referencias(material)


def test_protege_pasta_de_entrada():
    with pytest.raises(ValueError, match="separada"):
        processar_lote(RAIZ / "material", RAIZ / "material/solicitacoes")


def test_processamento_preserva_insumos(tmp_path):
    material = RAIZ / "material"
    antes = {p: p.read_bytes() for p in material.rglob("*") if p.is_file()}
    processar_lote(material, tmp_path / "saida")
    assert antes == {p: p.read_bytes() for p in antes}


def test_referencias_ausentes_e_lote_vazio_nao_produzem_resultados(tmp_path):
    with pytest.raises(OSError):
        processar_lote(tmp_path / "inexistente", tmp_path / "saida")
    material = tmp_path / "material"
    material.mkdir()
    for csv in (RAIZ / "material").glob("*.csv"):
        shutil.copy(csv, material)
    with pytest.raises(ValueError, match="nenhuma solicitação"):
        processar_lote(material, tmp_path / "saida")
    assert not (tmp_path / "saida").exists()


def test_cli_invalido_retorna_falha_mas_grava_resultados(tmp_path):
    material = tmp_path / "material"
    shutil.copytree(RAIZ / "material", material)
    (material / "solicitacoes/S01.json").write_text("{}", encoding="utf-8")
    processo = subprocess.run(
        [sys.executable, "-m", "vitalis", "--material", str(material), "--saida", str(tmp_path / "saida")],
        capture_output=True, text=True, check=False,
    )
    assert processo.returncode == 1
    assert len(list((tmp_path / "saida").glob("*.json"))) == 11


def test_cli_real(tmp_path):
    processo = subprocess.run(
        [sys.executable, "-m", "vitalis", "--material", str(RAIZ / "material"), "--saida", str(tmp_path / "saida")],
        capture_output=True, text=True, check=False,
    )
    assert processo.returncode == 0, processo.stderr
    assert "11 resultados" in processo.stdout
    assert len(list((tmp_path / "saida").glob("*.json"))) == 11
