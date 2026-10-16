"""Testa a integração sem depender de API ou de rede."""
import copy
import json
from pathlib import Path

from vitalis.__main__ import main, processar_lote
from vitalis.adaptadores.arquivos import carregar_referencias, ler_solicitacao
from vitalis.orquestracao.autorizacoes import (
    chave_idempotencia_exame,
    integrar_resultado_saudemais,
)
from vitalis.processamento import processar_solicitacao
from vitalis.adaptadores.arquivos import modelar_solicitacao

RAIZ = Path(__file__).resolve().parents[1]


def test_modo_local_permanece_identico(tmp_path):
    base = processar_lote(RAIZ / 'material', tmp_path / 'local')
    assert len(base) == 11
    assert sum(x['estado_final'] == 'PRONTA_PARA_AGENDAR' for x in base) == 2
    assert all('integracao_saudemais' not in x for x in base)


def test_integracao_em_lote_e_reenvio_nao_cria_autorizacao(monkeypatch, tmp_path):
    from vitalis.adaptadores import saudemais
    chamadas = []
    protocolos = {}

    def consultar_beneficiario(carteirinha):
        return {'situacao': 'SUSPENSO' if carteirinha == 'SM-1004' else 'ATIVO'}

    def solicitar_autorizacao(**kwargs):
        key = kwargs['chave_idempotencia']
        chamadas.append(copy.deepcopy(kwargs))
        if key not in protocolos:
            protocolos[key] = {'protocolo': f'AUT-{len(protocolos)+1:02}',
                               'codigo_tuss': kwargs['codigo_tuss'],
                               'carteirinha': kwargs['carteirinha']}
        return {**protocolos[key], 'situacao': 'EM_ANALISE'}

    def consultar_autorizacao(protocolo):
        pedido = next(v for v in protocolos.values() if v['protocolo'] == protocolo)
        situacao = 'NEGADA' if pedido['carteirinha'] == 'SM-1002' else (
            'PENDENTE_DOCUMENTACAO' if pedido['carteirinha'] == 'SM-1006' else 'AUTORIZADA')
        resposta = {**pedido, 'situacao': situacao}
        if situacao == 'AUTORIZADA':
            resposta['senha'] = 'SM123'
        else:
            resposta['motivo'] = 'Teste de negativa/documentação'
        return resposta

    monkeypatch.setattr(saudemais, 'consultar_beneficiario', consultar_beneficiario)
    monkeypatch.setattr(saudemais, 'solicitar_autorizacao', solicitar_autorizacao)
    monkeypatch.setattr(saudemais, 'consultar_autorizacao', consultar_autorizacao)
    saida = tmp_path / 'integracao'
    r = processar_lote(RAIZ / 'material', saida, integrar_saudemais=True)
    por_nome = {x['arquivo_entrada']: x for x in r}
    assert len(r) == 11
    assert len(list(saida.glob('S*.json'))) == 11
    assert [e['estado'] for e in por_nome['S03.json']['exames']] == [
        'LIBERADO', 'LIBERADO', 'LIBERADO'
    ]
    assert por_nome['S03.json']['estado_final'] in {'PRONTA_PARA_AGENDAR', 'REVISAO_HUMANA'}
    assert len(por_nome['S03.json']['integracao_saudemais']['autorizacoes']) == 2
    assert por_nome['S02.json']['exames'][0]['estado'] == 'AGUARDANDO_AUTORIZACAO'
    assert por_nome['S02.json']['integracao_saudemais']['autorizacoes'][0]['situacao'] == 'NEGADA'
    assert por_nome['S04.json']['integracao_saudemais']['situacao_beneficiario'] == 'SUSPENSO'
    assert por_nome['S06.json']['integracao_saudemais']['autorizacoes'][0]['situacao'] == 'PENDENTE_DOCUMENTACAO'
    assert por_nome['S11.json']['integracao_saudemais']['duplicado_de_arquivo'] == 'S03.json'
    assert len([c for c in chamadas if c['carteirinha'] == 'SM-1003']) == 2
    assert not any(c['carteirinha'] == 'SM-1004' for c in chamadas)
    assert json.loads((saida / 'S03.json').read_text('utf-8')) == por_nome['S03.json']

    # A mesma execução deve reutilizar as mesmas chaves por arquivo e exame.
    processar_lote(RAIZ / 'material', saida, integrar_saudemais=True)
    assert len(protocolos) == len({c['chave_idempotencia'] for c in chamadas})


def test_api_indisponivel_nao_impede_gravar_os_11(monkeypatch, tmp_path):
    from vitalis.adaptadores import saudemais
    def erro(_):
        raise ConnectionError('offline')
    monkeypatch.setattr(saudemais, 'consultar_beneficiario', erro)
    r = processar_lote(RAIZ / 'material', tmp_path / 'falha', integrar_saudemais=True)
    assert len(r) == 11
    assert len(list((tmp_path/'falha').glob('S*.json'))) == 11
    s03 = r[2]
    assert s03['estado_final'] == 'REVISAO_HUMANA'
    assert s03['integracao_saudemais']['falha_tecnica'] is True
    assert all(e['estado'] == 'AGUARDANDO_AUTORIZACAO' for e in s03['exames'] if e['codigo_interno'] in {'USG-ABD','VITD'})


def test_chave_estavel_e_diferente_por_entrada():
    from vitalis.adaptadores.arquivos import carregar_referencias
    refs = carregar_referencias(RAIZ / 'material')
    dados = ler_solicitacao(RAIZ / 'material/solicitacoes/S03.json')
    base = processar_solicitacao(modelar_solicitacao(dados), refs, 'S03.json')
    item = base['exames'][0]
    chave = chave_idempotencia_exame('S03.json', dados, item)
    assert chave == chave_idempotencia_exame('S03.json', dados, item)
    assert chave != chave_idempotencia_exame('S11.json', dados, item)
    assert chave != chave_idempotencia_exame('S03.json', dados, base['exames'][2])
