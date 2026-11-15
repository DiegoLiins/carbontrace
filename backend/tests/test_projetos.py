"""Prompt 07 — cadastro, consulta, validação, visibilidade, responsável e histórico de projetos."""

import pytest

from tests.conftest import executar, projeto_aprovado


def _novo(client, vendedor, **extra):
    corpo = {"nome": "[FICTÍCIO] Recuperação de Mangue", "tipo": "REFLORESTAMENTO", "localizacao": "Recife - PE",
             "area_hectares": "35.20", "data_inicio": "2025-01-01", "data_termino_prevista": "2030-12-31", **extra}
    return client.post("/api/projetos", headers=vendedor["headers"], json=corpo)


@pytest.fixture
def base(client, fabrica):
    vendedor = fabrica.usuario("VENDEDOR")
    cert = fabrica.usuario("CERTIFICADORA")
    r = _novo(client, vendedor, id_certificadora=cert["id_certificadora"], metodologias=[fabrica.metodologia()])
    assert r.status_code == 201, r.text
    return {"vendedor": vendedor, "cert": cert, "projeto": r.json()}


# Cadastro e validação ----------------------------------------------------------

def test_cadastro_associa_empresa_e_responsavel(client, base):
    p, v = base["projeto"], base["vendedor"]
    assert p["status"] == "EM_ANALISE"
    assert p["id_empresa"] == v["id_empresa"]
    assert p["responsavel"]["id_usuario"] == v["id"]
    assert p["certificadora"]["id_certificadora"] == base["cert"]["id_certificadora"]
    assert len(p["metodologias"]) == 1


def test_cadastro_ignora_campos_de_controle(client, fabrica):
    v, outra = fabrica.usuario("VENDEDOR"), fabrica.empresa()
    outro = fabrica.usuario("VENDEDOR", id_empresa=outra)
    r = _novo(client, v, id_empresa=outra, status="APROVADO", id_usuario_responsavel=outro["id"])
    assert r.status_code == 201, r.text
    assert (r.json()["status"], r.json()["id_empresa"], r.json()["responsavel"]["id_usuario"]) == \
        ("EM_ANALISE", v["id_empresa"], v["id"])


@pytest.mark.parametrize("extra", [
    {"nome": "ab"},
    {"nome": "x" * 151},
    {"area_hectares": "0"},
    {"area_hectares": "-5"},
    {"data_inicio": "2025-06-01", "data_termino_prevista": "2025-01-01"},
    {"data_inicio": "não é data"},
    {"tipo": "x" * 51},
    {"metodologias": [1] * 21},
])
def test_cadastro_rejeita_dados_invalidos(client, fabrica, extra):
    r = _novo(client, fabrica.usuario("VENDEDOR"), **extra)
    assert r.status_code == 422, r.text
    assert r.json()["codigo"] == "DADOS_INVALIDOS"


def test_cadastro_valida_referencias(client, fabrica):
    v = fabrica.usuario("VENDEDOR")
    assert _novo(client, v, id_certificadora=999999).status_code == 404
    assert _novo(client, v, metodologias=[999999]).status_code == 400
    inativa = fabrica.certificadora()
    executar("UPDATE certificadora SET status = 'INATIVA' WHERE id_certificadora = %s", inativa)
    assert _novo(client, v, id_certificadora=inativa).status_code == 400


@pytest.mark.parametrize("perfil", ["ADMINISTRADOR", "COMPRADOR", "AUDITOR", "CERTIFICADORA"])
def test_somente_vendedor_cadastra(client, fabrica, perfil):
    assert _novo(client, fabrica.usuario(perfil)).status_code == 403


def test_cadastro_sem_login(client):
    assert client.post("/api/projetos", json={"nome": "Projeto"}).status_code == 401


# Visibilidade -------------------------------------------------------------------

def _rotas(pid):
    return [f"/api/projetos/{pid}", f"/api/projetos/{pid}/monitoramentos",
            f"/api/projetos/{pid}/evidencias", f"/api/projetos/{pid}/historico"]


def _ids(client, usuario, consulta=""):
    r = client.get(f"/api/projetos{consulta}", headers=usuario["headers"])
    assert r.status_code == 200, r.text
    return {p["id_projeto"] for p in r.json()}


def test_projeto_em_analise_visivel_so_para_quem_participa(client, fabrica, base):
    pid = base["projeto"]["id_projeto"]
    colega = fabrica.usuario("VENDEDOR", id_empresa=base["vendedor"]["id_empresa"])
    permitidos = [base["vendedor"], colega, base["cert"], fabrica.usuario("ADMINISTRADOR"), fabrica.usuario("AUDITOR")]
    negados = [fabrica.usuario("VENDEDOR"), fabrica.usuario("COMPRADOR"), fabrica.usuario("CERTIFICADORA")]
    for u in permitidos:
        assert pid in _ids(client, u)
        assert all(client.get(rota, headers=u["headers"]).status_code == 200 for rota in _rotas(pid))
    for u in negados:
        assert pid not in _ids(client, u)
        assert all(client.get(rota, headers=u["headers"]).status_code == 404 for rota in _rotas(pid))
        linhas = client.get("/api/relatorios/co2", headers=u["headers"]).json()
        assert pid not in {linha["id_projeto"] for linha in linhas}


def test_projeto_aprovado_e_suspenso_visivel_para_todos(client, fabrica):
    v, cert = fabrica.usuario("VENDEDOR"), fabrica.usuario("CERTIFICADORA")
    projeto, _ = projeto_aprovado(client, v, cert, fabrica.metodologia())
    pid = projeto["id_projeto"]
    outros = [fabrica.usuario("VENDEDOR"), fabrica.usuario("COMPRADOR"), fabrica.usuario("CERTIFICADORA")]
    for u in outros:
        assert all(client.get(rota, headers=u["headers"]).status_code == 200 for rota in _rotas(pid))
    admin = fabrica.usuario("ADMINISTRADOR")
    assert client.post(f"/api/projetos/{pid}/situacao", headers=admin["headers"], json={"status": "SUSPENSO"}).status_code == 200
    for u in outros:
        assert client.get(f"/api/projetos/{pid}", headers=u["headers"]).json()["status"] == "SUSPENSO"


def test_projeto_rejeitado_some_para_terceiros(client, fabrica, base):
    pid = base["projeto"]["id_projeto"]
    assert client.post(f"/api/projetos/{pid}/enviar", headers=base["vendedor"]["headers"]).status_code == 200
    r = client.post(f"/api/projetos/{pid}/certificacao", headers=base["cert"]["headers"],
                    json={"aprovado": False, "parecer": "Documentação insuficiente"})
    assert r.status_code == 200, r.text
    assert client.get(f"/api/projetos/{pid}", headers=fabrica.usuario("COMPRADOR")["headers"]).status_code == 404
    assert client.get(f"/api/projetos/{pid}", headers=base["vendedor"]["headers"]).json()["status"] == "REJEITADO"


def test_projeto_inexistente(client, fabrica):
    assert client.get("/api/projetos/999999", headers=fabrica.usuario("ADMINISTRADOR")["headers"]).status_code == 404


# Consulta --------------------------------------------------------------------------

def test_filtros_e_busca(client, fabrica, base):
    v, pid = base["vendedor"], base["projeto"]["id_projeto"]
    outro = _novo(client, v, nome="[FICTÍCIO] Energia Solar 100%", tipo="ENERGIA").json()["id_projeto"]
    assert _ids(client, v, "?busca=Mangue") == {pid}
    assert _ids(client, v, "?busca=energia") == {outro}
    assert _ids(client, v, "?busca=100%25") == {outro}
    assert _ids(client, v, "?busca=%25") == {outro}
    assert _ids(client, v, "?busca=_") == set()
    assert {pid, outro} <= _ids(client, v, "?status=EM_ANALISE")
    assert pid not in _ids(client, v, "?status=APROVADO")
    assert _ids(client, v, "?meus=true") == {pid, outro}
    assert client.get("/api/projetos?status=INVALIDO", headers=v["headers"]).status_code == 422


def test_monitoramento_e_evidencias_consultaveis(client, fabrica):
    v, cert = fabrica.usuario("VENDEDOR"), fabrica.usuario("CERTIFICADORA")
    projeto, _ = projeto_aprovado(client, v, cert, fabrica.metodologia())
    pid = projeto["id_projeto"]
    mon = client.post(f"/api/projetos/{pid}/monitoramentos", headers=v["headers"],
                      json={"periodo_inicio": "2025-01-01", "periodo_fim": "2025-06-30", "descricao": "1º semestre"}).json()
    mid = mon["id_monitoramento"]
    for tipo, qtd in (("REMOCAO", "12.5"), ("EMISSAO", "2.5")):
        assert client.post(f"/api/monitoramentos/{mid}/registros", headers=v["headers"],
                           json={"tipo": tipo, "quantidade_tco2e": qtd, "data_registro": "2025-06-30"}).status_code == 201
    ev = client.post(f"/api/projetos/{pid}/evidencias", headers=v["headers"], json={
        "titulo": "Laudo de campo", "tipo": "LAUDO", "caminho_arquivo": "https://exemplo.org/laudo.pdf", "id_monitoramento": mid})
    assert ev.status_code == 201, ev.text
    comprador = fabrica.usuario("COMPRADOR")
    mons = client.get(f"/api/projetos/{pid}/monitoramentos", headers=comprador["headers"]).json()
    assert mons[0]["id_monitoramento"] == mid and len(mons[0]["registros"]) == 2
    assert float(mons[0]["saldo_liquido_tco2e"]) == 10.0
    evid = client.get(f"/api/projetos/{pid}/evidencias", headers=comprador["headers"]).json()
    assert evid[0]["id_monitoramento"] == mid and evid[0]["caminho_arquivo"].startswith("https://")


def test_evidencia_validada(client, base):
    pid, h = base["projeto"]["id_projeto"], base["vendedor"]["headers"]
    corpo = {"titulo": "Foto", "tipo": "FOTO", "caminho_arquivo": "javascript:alert(1)"}
    assert client.post(f"/api/projetos/{pid}/evidencias", headers=h, json=corpo).status_code == 422
    corpo["caminho_arquivo"], corpo["id_monitoramento"] = "https://exemplo.org/f.jpg", 999999
    assert client.post(f"/api/projetos/{pid}/evidencias", headers=h, json=corpo).status_code == 404


# Responsável ---------------------------------------------------------------------

def test_troca_de_responsavel(client, fabrica, base):
    pid, v = base["projeto"]["id_projeto"], base["vendedor"]
    colega = fabrica.usuario("VENDEDOR", id_empresa=v["id_empresa"])
    lista = client.get(f"/api/projetos/{pid}/responsaveis", headers=v["headers"]).json()
    assert {u["id_usuario"] for u in lista} == {v["id"], colega["id"]}
    r = client.patch(f"/api/projetos/{pid}", headers=v["headers"], json={"id_usuario_responsavel": colega["id"]})
    assert r.status_code == 200, r.text
    assert r.json()["responsavel"]["id_usuario"] == colega["id"]
    admin = fabrica.usuario("ADMINISTRADOR")
    r = client.patch(f"/api/projetos/{pid}", headers=admin["headers"], json={"id_usuario_responsavel": v["id"]})
    assert r.json()["responsavel"]["id_usuario"] == v["id"]


def test_responsavel_invalido(client, fabrica, base):
    pid, v = base["projeto"]["id_projeto"], base["vendedor"]
    inativo = fabrica.usuario("VENDEDOR", id_empresa=v["id_empresa"])
    executar("UPDATE usuario SET ativo = 0 WHERE id_usuario = %s", inativo["id"])
    candidatos = [fabrica.usuario("VENDEDOR")["id"], fabrica.usuario("COMPRADOR", id_empresa=v["id_empresa"])["id"],
                  fabrica.usuario("AUDITOR")["id"], inativo["id"], 999999]
    for uid in candidatos:
        r = client.patch(f"/api/projetos/{pid}", headers=v["headers"], json={"id_usuario_responsavel": uid})
        assert r.status_code == 400 and r.json()["codigo"] == "RESPONSAVEL_INVALIDO", r.text
    assert client.patch(f"/api/projetos/{pid}", headers=v["headers"], json={"id_usuario_responsavel": None}).status_code == 422


def test_responsavel_so_pela_empresa_ou_admin(client, fabrica, base):
    pid = base["projeto"]["id_projeto"]
    for perfil in ("VENDEDOR", "COMPRADOR", "AUDITOR", "CERTIFICADORA"):
        u = fabrica.usuario(perfil)
        r = client.patch(f"/api/projetos/{pid}", headers=u["headers"], json={"id_usuario_responsavel": u["id"]})
        assert r.status_code == 403, (perfil, r.text)
        assert client.get(f"/api/projetos/{pid}/responsaveis", headers=u["headers"]).status_code == 403


def test_responsavel_trocavel_apos_aprovacao(client, fabrica):
    v, cert = fabrica.usuario("VENDEDOR"), fabrica.usuario("CERTIFICADORA")
    projeto, _ = projeto_aprovado(client, v, cert, fabrica.metodologia())
    colega = fabrica.usuario("VENDEDOR", id_empresa=v["id_empresa"])
    pid = projeto["id_projeto"]
    assert client.patch(f"/api/projetos/{pid}", headers=v["headers"],
                        json={"id_usuario_responsavel": colega["id"]}).status_code == 200
    r = client.patch(f"/api/projetos/{pid}", headers=v["headers"], json={"id_usuario_responsavel": v["id"], "nome": "Outro nome"})
    assert r.status_code == 400 and r.json()["codigo"] == "PROJETO_NAO_EDITAVEL"


# Histórico -----------------------------------------------------------------------

def test_historico_do_projeto(client, fabrica):
    v, cert = fabrica.usuario("VENDEDOR"), fabrica.usuario("CERTIFICADORA")
    projeto, _ = projeto_aprovado(client, v, cert, fabrica.metodologia())
    outro, _ = projeto_aprovado(client, v, cert, fabrica.metodologia())
    pid = projeto["id_projeto"]
    mid = client.post(f"/api/projetos/{pid}/monitoramentos", headers=v["headers"],
                      json={"periodo_inicio": "2025-01-01", "periodo_fim": "2025-06-30"}).json()["id_monitoramento"]
    client.post(f"/api/projetos/{pid}/evidencias", headers=v["headers"],
                json={"titulo": "Relatório", "tipo": "RELATORIO", "caminho_arquivo": "https://exemplo.org/r.pdf"})
    admin = fabrica.usuario("ADMINISTRADOR")
    client.post(f"/api/projetos/{pid}/situacao", headers=admin["headers"], json={"status": "SUSPENSO"})
    eventos = client.get(f"/api/projetos/{pid}/historico", headers=fabrica.usuario("COMPRADOR")["headers"]).json()
    assert [e["acao"] for e in eventos] == ["CRIAR_PROJETO", "ENVIAR_CERTIFICACAO", "CERTIFICAR_PROJETO",
                                            "CRIAR_MONITORAMENTO", "ADICIONAR_EVIDENCIA", "ALTERAR_SITUACAO_PROJETO"]
    assert eventos[0]["usuario"]["id_usuario"] == v["id"]
    assert eventos[2]["usuario"]["perfil"] == "CERTIFICADORA"
    assert eventos[3]["id_registro_afetado"] == str(mid)
    assert eventos[-1]["detalhes"] == {"status": "SUSPENSO"}
    assert all(e["entidade"] != "projeto" or e["id_registro_afetado"] == str(pid) for e in eventos)
    assert "endereco_ip" not in eventos[0]
    assert outro["id_projeto"] != pid
